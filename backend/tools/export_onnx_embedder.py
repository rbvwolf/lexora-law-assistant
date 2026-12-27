"""Export the embedding model for the light "onnx" backend (app/services/embeddings.py).

Writes into --out:
    encoder.onnx                transformer encoder graph (fp32), input = inputs_embeds
    encoder.onnx.data           its weights, each aligned to 64 KB so onnxruntime memory-maps them
    word_embeddings_int8.npy    word-embedding table, int8 with one scale per row (memory-mapped)
    word_embeddings_scale.npy   float32 scales
    sentencepiece.bpe.model     the model's own SentencePiece tokenizer (~5 MB)
    embedder.json               source model and settings

Then it checks the result against the original sentence-transformers model on the law corpus and
the eval queries: token ids must be identical and every vector must keep a cosine similarity of at
least --min-cosine, otherwise the export fails.

Why the encoder stays fp32: int8 encoders were measured on the 27 in-scope eval scenarios and lost
retrieval quality (hit@5 19-25/27, MRR 0.45-0.68 instead of 27/27 and 0.748), and fp16 weights are
widened to fp32 by onnxruntime on CPU anyway. Only the word-embedding table is int8: it holds
192M of the model's 278M parameters, loses nothing measurable (27/27, MRR 0.748) and is read
memory-mapped, so it costs almost no RAM.

Needs the build-only packages torch, transformers, onnx, onnxruntime, sentencepiece,
sentence-transformers. Usage (from backend/):
    python -m tools.export_onnx_embedder --out ../models/e5-base-onnx
"""

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from app.core.config import format_passage, format_query, settings
from app.services.embeddings import OnnxEmbedder, piece_ids_to_model_ids

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LAW_FILES = ("tbk_kira.json", "tbk_temerrut.json", "tkhk_tuketici.json", "ik_is.json")


def export(model_name: str, out: Path) -> None:
    import torch
    from huggingface_hub import hf_hub_download
    from transformers import AutoModel, AutoTokenizer

    out.mkdir(parents=True, exist_ok=True)
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    base = AutoModel.from_pretrained(model_name).eval()

    table = base.embeddings.word_embeddings.weight.detach().numpy().astype(np.float32)
    scale = np.abs(table).max(axis=1) / 127.0
    scale[scale == 0] = 1.0
    quantized = np.clip(np.round(table / scale[:, None]), -127, 127).astype(np.int8)
    np.save(out / "word_embeddings_int8.npy", quantized)
    np.save(out / "word_embeddings_scale.npy", scale.astype(np.float32))

    class Encoder(torch.nn.Module):
        """Keyword call, so the export does not depend on forward()'s argument order."""

        def __init__(self, model):
            super().__init__()
            self.model = model

        def forward(self, inputs_embeds, attention_mask):
            return self.model(inputs_embeds=inputs_embeds, attention_mask=attention_mask).last_hidden_state

    sample = tokenizer(["query: örnek"], return_tensors="pt")
    fp32_path = out / "encoder.onnx"  # rewritten below with aligned external weights
    torch.onnx.export(
        Encoder(base).eval(),
        (base.embeddings.word_embeddings(sample["input_ids"]), sample["attention_mask"]),
        str(fp32_path),
        input_names=["inputs_embeds", "attention_mask"],
        output_names=["last_hidden_state"],
        dynamic_axes={name: {0: "batch", 1: "sequence"} for name in ("inputs_embeds", "attention_mask", "last_hidden_state")},
        opset_version=17,
        dynamo=False,
    )

    externalize_aligned(fp32_path)
    shutil.copyfile(hf_hub_download(model_name, "sentencepiece.bpe.model"), out / "sentencepiece.bpe.model")
    (out / "embedder.json").write_text(
        json.dumps(
            {
                "source_model": model_name,
                "format": "xlmr-split-v1",
                "encoder": "fp32",
                "word_embeddings": "int8 per-row",
                "max_length": 512,
                "pooling": "mean",
                "normalize": True,
                "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def externalize_aligned(model_path: Path, align: int = 65536, threshold: int = 1024) -> None:
    """Move the weights into <model>.data, each at an offset aligned to 64 KB.

    onnxruntime memory-maps aligned external initializers on Linux instead of copying them onto
    the heap, so the ~340 MB of encoder weights count as reclaimable page cache, not as process
    memory (measured in a 512 MB container: 486 MB -> 154 MB anonymous memory). onnx.save's own
    external-data writer does not align offsets, hence this small writer.
    """
    import onnx
    from onnx import TensorProto

    model = onnx.load(str(model_path))
    data_name = model_path.name + ".data"
    with open(model_path.with_name(data_name), "wb") as data:
        for tensor in model.graph.initializer:
            if not tensor.HasField("raw_data") or len(tensor.raw_data) < threshold:
                continue
            data.write(b"\0" * ((-data.tell()) % align))
            offset, length = data.tell(), len(tensor.raw_data)
            data.write(tensor.raw_data)
            tensor.ClearField("raw_data")
            tensor.data_location = TensorProto.EXTERNAL
            del tensor.external_data[:]
            for key, value in (("location", data_name), ("offset", str(offset)), ("length", str(length))):
                entry = tensor.external_data.add()
                entry.key, entry.value = key, value
    onnx.save(model, str(model_path))


def verification_texts() -> list:
    scenarios = json.loads((PROJECT_ROOT / "data" / "eval" / "eval_scenarios.json").read_text(encoding="utf-8"))
    texts = [format_query(s["query"]) for s in scenarios["scenarios"]]
    for name in LAW_FILES:
        for article in json.loads((PROJECT_ROOT / "data" / "laws" / name).read_text(encoding="utf-8")):
            texts.append(format_passage(f"{article.get('title') or ''}\n{article['text']}"))
    return texts


def verify(model_name: str, out: Path, min_cosine: float) -> None:
    from sentence_transformers import SentenceTransformer
    from transformers import AutoTokenizer

    texts = verification_texts()
    onnx = OnnxEmbedder(str(out))
    reference_tok = AutoTokenizer.from_pretrained(model_name)
    mismatched = [
        t[:50] for t in texts
        if piece_ids_to_model_ids(onnx._sp.encode(t)) != reference_tok(t, truncation=True, max_length=512)["input_ids"]
    ]
    if mismatched:
        raise SystemExit(f"Token ids differ from the reference tokenizer for {len(mismatched)} texts, e.g. {mismatched[:3]}")

    got = np.array(onnx.encode(texts))
    ref = SentenceTransformer(model_name).encode(texts, normalize_embeddings=True, batch_size=16)
    cosines = (got * ref).sum(axis=1)
    print(f"verified {len(texts)} texts: token ids identical; cosine min {cosines.min():.4f}, mean {cosines.mean():.4f}")
    if cosines.min() < min_cosine:
        raise SystemExit(f"Cosine similarity {cosines.min():.4f} is below --min-cosine {min_cosine}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", default=settings.EMBEDDING_MODEL_NAME)
    parser.add_argument("--out", type=Path, default=Path(settings.EMBEDDING_ONNX_DIR))
    parser.add_argument("--min-cosine", type=float, default=0.99)
    parser.add_argument("--skip-verify", action="store_true")
    args = parser.parse_args()

    export(args.model, args.out)
    for f in sorted(args.out.iterdir()):
        print(f"{f.name:28s} {f.stat().st_size / 1e6:8.1f} MB")
    if not args.skip_verify:
        verify(args.model, args.out, args.min_cosine)


if __name__ == "__main__":
    main()
