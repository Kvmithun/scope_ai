from functools import lru_cache
import json, os, hashlib
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np

read = lambda path: json.loads(Path(path).read_text())


class Index:
    mode = "TF-IDF"

    def __init__(self, c):
        self.chunks = read("sources.json") + [
            dict(
                source=c["source"], verified=c["verified"], fact=t, version=c["version"]
            )
            for t in [p["name"] + " " + p["includes"] for p in c["packages"]]
            + [
                c["terms"],
                "Website maintenance monthly care backups and updates",
                "Website migration redesign payment gateway CMS WhatsApp automation and API add-ons",
            ]
        ]
        docs = [" ".join(d["fact"].split()) for d in self.chunks]
        self.vec = TfidfVectorizer(stop_words="english")
        self.matrix = self.vec.fit_transform(docs)
        if os.getenv("SEMANTIC", "1") == "0":
            return
        try:
            import faiss
            import torch

            torch.backends.mkldnn.enabled = False
            torch.set_num_threads(1)
            from sentence_transformers import SentenceTransformer

            name = (
                os.getenv("EMBEDDING_MODEL") or "sentence-transformers/all-MiniLM-L6-v2"
            )
            self.encoder = SentenceTransformer(
                name, local_files_only=True, device="cpu"
            )
            file = hashlib.sha256((name + str(docs)).encode()).hexdigest() + ".faiss"
            if Path(file).exists():
                self.index = faiss.read_index(file)
            else:
                a = self.encoder.encode(docs, normalize_embeddings=True)
                self.index = faiss.IndexFlatIP(a.shape[1])
                self.index.add(a)
                faiss.write_index(self.index, file)
            self.mode = "MiniLM + FAISS + TF-IDF"
        except Exception:
            pass

    def search(self, text, k=3):
        # Cache catalogue probes only, never customer text across sessions.
        if text in ("checkout", "analytics", "maintenance", "CMS"):
            return [dict(x) for x in self.catalogue_probe(text, k)]
        return self._search(text, k)

    @lru_cache(maxsize=16)
    def catalogue_probe(self, text, k):
        return self._search(text, k)

    def _search(self, text, k=3):
        a = (self.matrix @ self.vec.transform([text]).T).toarray().flatten()
        if self.mode != "TF-IDF":
            scores, idx = self.index.search(
                self.encoder.encode([text], normalize_embeddings=True), len(a)
            )
            a = 0.4 * a
            a[idx[0]] += 0.6 * scores[0]
        return [
            dict(**self.chunks[i], score=round(float(a[i]), 3))
            for i in np.argsort(-a)[:k]
            if a[i] > 0.12
        ]


if __name__ == "__main__":
    print(Index(read("catalogue.json")).mode)
