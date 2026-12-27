"""Embedding backends (app/services/embeddings.py).

Most tests need no model files. The last test compares the exported ONNX embedder with the
original sentence-transformers model and runs only when the export exists
(python -m tools.export_onnx_embedder).
"""

from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from app.core.config import settings
from app.services import embeddings
from app.services.embeddings import (
    BOS_ID,
    EOS_ID,
    PAD_ID,
    UNK_ID,
    OnnxEmbedder,
    create_embedder,
    mean_pool_normalize,
    pad_batch,
    piece_ids_to_model_ids,
)


def test_piece_ids_are_shifted_and_wrapped():
    # SentencePiece id 0 is <unk>; every other id moves up by the fairseq offset of 1
    assert piece_ids_to_model_ids([5, 0, 17]) == [BOS_ID, 6, UNK_ID, 18, EOS_ID]


def test_piece_ids_truncated_to_max_length():
    ids = piece_ids_to_model_ids(list(range(1, 1000)), max_length=512)
    assert len(ids) == 512
    assert ids[0] == BOS_ID and ids[-1] == EOS_ID


def test_pad_batch_right_pads_with_mask():
    ids, mask = pad_batch([[0, 7, 2], [0, 2]])
    assert ids.tolist() == [[0, 7, 2], [0, 2, PAD_ID]]
    assert mask.tolist() == [[1, 1, 1], [1, 1, 0]]
    assert ids.dtype == np.int64 and mask.dtype == np.int64


def test_mean_pool_ignores_padding_and_normalizes():
    hidden = np.array([[[1.0, 0.0], [3.0, 0.0], [100.0, 100.0]]], dtype=np.float32)
    mask = np.array([[1, 1, 0]])
    pooled = mean_pool_normalize(hidden, mask)
    assert np.allclose(pooled, [[1.0, 0.0]])  # mean of the two real tokens, unit length


def test_missing_onnx_files_raise(tmp_path):
    with pytest.raises(FileNotFoundError) as exc_info:
        OnnxEmbedder(str(tmp_path))
    assert "encoder.onnx" in str(exc_info.value)


def test_create_embedder_uses_configured_backend(monkeypatch):
    from types import SimpleNamespace

    sentinel_onnx = SimpleNamespace(model_name="intfloat/multilingual-e5-base")
    sentinel_st = object()
    monkeypatch.setattr(settings, "EMBEDDING_BACKEND", "onnx")
    with patch.object(embeddings, "OnnxEmbedder", return_value=sentinel_onnx) as onnx_cls:
        assert create_embedder("intfloat/multilingual-e5-base") is sentinel_onnx
    onnx_cls.assert_called_once_with(settings.EMBEDDING_ONNX_DIR)

    monkeypatch.setattr(settings, "EMBEDDING_BACKEND", "sentence-transformers")
    with patch.object(embeddings, "SentenceTransformerEmbedder", return_value=sentinel_st) as st_cls:
        assert create_embedder("intfloat/multilingual-e5-base") is sentinel_st
    st_cls.assert_called_once_with("intfloat/multilingual-e5-base")


def test_rag_service_does_not_import_torch_stack():
    """The light image has no torch: importing the retrieval path must not need it."""
    import ast

    for module in ("app/services/rag_service.py", "app/services/embeddings.py"):
        tree = ast.parse((Path(__file__).resolve().parents[1] / module).read_text(encoding="utf-8"))
        top_level = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
        names = {a.name.split(".")[0] for n in top_level for a in n.names} | {
            (n.module or "").split(".")[0] for n in top_level if isinstance(n, ast.ImportFrom)
        }
        assert not names & {"torch", "sentence_transformers", "transformers"}, module


_EXPORT_DIR = (Path(__file__).resolve().parents[2] / "models" / "e5-base-onnx")


@pytest.mark.skipif(not (_EXPORT_DIR / "embedder.json").is_file(), reason="ONNX export not present")
def test_onnx_embedder_matches_sentence_transformers():
    from sentence_transformers import SentenceTransformer

    texts = [
        "query: Ev sahibim kirayı %90 artırmak istiyor, bu yasal mı?",
        "query: İşten çıkarıldım, ihbar süresi ne kadar?",
        "passage: Kiracı, kiralananın tesliminden sonra muaccel olan kira bedelini ödemezse",
    ]
    got = np.array(OnnxEmbedder(str(_EXPORT_DIR)).encode(texts))
    ref = SentenceTransformer("intfloat/multilingual-e5-base").encode(texts, normalize_embeddings=True)
    assert (got * ref).sum(axis=1).min() > 0.99
