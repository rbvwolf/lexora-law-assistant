"""Embedding backends shared by retrieval (rag_service) and indexing (scripts/ingest_laws.py).

Both return L2-normalised vectors for texts that already carry the e5 "query: " / "passage: "
prefix (see app.core.config.format_query / format_passage).

- "sentence-transformers" (default): the original model through torch. Used for development,
  evaluation and the full Docker image.
- "onnx": the same multilingual-e5-base weights exported by tools/export_onnx_embedder.py for
  hosts with 512 MB of RAM and no torch. The word-embedding table (192M of the 278M parameters)
  stays on disk as an int8, memory-mapped array, so only the rows of a query's tokens are read;
  the encoder runs as an fp32 ONNX graph whose weights are memory-mapped from a 64 KB-aligned
  data file (page cache, not process memory) and not pre-packed; tokenisation uses the
  5 MB SentencePiece model instead of the fast tokenizer (~260 MB in memory). Token ids are
  identical to the fast tokenizer's and retrieval on the eval set is unchanged (hit@5 27/27,
  MRR 0.748); see reports/LIGHTWEIGHT_EMBEDDINGS.md.
"""

import json
import logging
from pathlib import Path
from typing import List, Protocol, Sequence

from app.core.config import settings

logger = logging.getLogger(__name__)

# XLM-RoBERTa / fairseq special ids and the offset between SentencePiece and model ids
BOS_ID, PAD_ID, EOS_ID, UNK_ID = 0, 1, 2, 3
FAIRSEQ_OFFSET = 1
MAX_LENGTH = 512

ONNX_FILES = (
    "encoder.onnx",
    "encoder.onnx.data",
    "word_embeddings_int8.npy",
    "word_embeddings_scale.npy",
    "sentencepiece.bpe.model",
    "embedder.json",
)


class Embedder(Protocol):
    def encode(self, texts: Sequence[str]) -> List[List[float]]:
        """Return one L2-normalised vector per text."""


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer  # heavy (torch): imported only here

        self.model_name = model_name
        self._model = SentenceTransformer(model_name)

    def encode(self, texts: Sequence[str]) -> List[List[float]]:
        return self._model.encode(list(texts), normalize_embeddings=True, batch_size=32).tolist()


def piece_ids_to_model_ids(piece_ids: Sequence[int], max_length: int = MAX_LENGTH) -> List[int]:
    """SentencePiece ids -> XLM-R ids: shift by the fairseq offset (unknown -> <unk>), truncate,
    and wrap in <s> ... </s>. Matches transformers' XLMRobertaTokenizer(Fast) exactly."""
    body = [UNK_ID if p == 0 else p + FAIRSEQ_OFFSET for p in piece_ids][: max_length - 2]
    return [BOS_ID, *body, EOS_ID]


def pad_batch(sequences: Sequence[Sequence[int]]):
    """Right-pad to the longest sequence; returns (input_ids, attention_mask) as int64 arrays."""
    import numpy as np

    width = max(len(s) for s in sequences)
    ids = np.full((len(sequences), width), PAD_ID, dtype=np.int64)
    mask = np.zeros((len(sequences), width), dtype=np.int64)
    for row, seq in enumerate(sequences):
        ids[row, : len(seq)] = seq
        mask[row, : len(seq)] = 1
    return ids, mask


def mean_pool_normalize(hidden, mask):
    """e5 pooling: mean over real tokens, then L2 normalisation."""
    import numpy as np

    weights = mask[..., None].astype(np.float32)
    pooled = (hidden * weights).sum(axis=1) / np.clip(weights.sum(axis=1), 1e-9, None)
    return pooled / np.clip(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12, None)


class OnnxEmbedder:
    def __init__(self, model_dir: str, batch_size: int = 8) -> None:
        import numpy as np
        import onnxruntime as ort
        import sentencepiece as spm

        path = Path(model_dir)
        missing = [name for name in ONNX_FILES if not (path / name).is_file()]
        if missing:
            raise FileNotFoundError(f"ONNX embedder files missing in {path}: {missing}")
        self.meta = json.loads((path / "embedder.json").read_text(encoding="utf-8"))
        self.model_name = self.meta.get("source_model", "")
        self.batch_size = batch_size
        self._sp = spm.SentencePieceProcessor(model_file=str(path / "sentencepiece.bpe.model"))
        # Memory-mapped: only the rows of the tokens actually used are read from disk
        self._table = np.load(path / "word_embeddings_int8.npy", mmap_mode="r")
        self._scale = np.load(path / "word_embeddings_scale.npy")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1  # small hosts have a fraction of a CPU
        # Pre-packing keeps a second, re-laid-out copy of every weight matrix (~60 MB here)
        options.add_session_config_entry("session.disable_prepacking", "1")
        options.enable_cpu_mem_arena = False
        self._session = ort.InferenceSession(
            str(path / "encoder.onnx"), options, providers=["CPUExecutionProvider"]
        )

    def encode(self, texts: Sequence[str]) -> List[List[float]]:
        import numpy as np

        vectors = []
        texts = list(texts)
        for start in range(0, len(texts), self.batch_size):
            chunk = texts[start : start + self.batch_size]
            ids, mask = pad_batch([piece_ids_to_model_ids(self._sp.encode(t)) for t in chunk])
            embeds = self._table[ids].astype(np.float32) * self._scale[ids][..., None]
            hidden = self._session.run(None, {"inputs_embeds": embeds, "attention_mask": mask})[0]
            vectors.append(mean_pool_normalize(hidden, mask))
        return np.concatenate(vectors).tolist() if vectors else []


def create_embedder(model_name: str) -> Embedder:
    """Embedder for the configured backend (settings.EMBEDDING_BACKEND)."""
    if settings.EMBEDDING_BACKEND == "onnx":
        embedder = OnnxEmbedder(settings.EMBEDDING_ONNX_DIR)
        if embedder.model_name and embedder.model_name != model_name:
            logger.warning(
                "ONNX embedder was exported from %s but EMBEDDING_MODEL_NAME is %s",
                embedder.model_name,
                model_name,
            )
        logger.info("Embedding backend: onnx (%s)", settings.EMBEDDING_ONNX_DIR)
        return embedder
    logger.info("Embedding backend: sentence-transformers (%s)", model_name)
    return SentenceTransformerEmbedder(model_name)
