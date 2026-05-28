import re

from app.domain.entities import ChunkSearchMatch


class LexicalReranker:
    def rerank(self, question: str, matches: list[ChunkSearchMatch], limit: int) -> list[ChunkSearchMatch]:
        query_terms = set(self._terms(question))
        reranked: list[ChunkSearchMatch] = []
        for match in matches:
            chunk_terms = set(self._terms(match.text))
            overlap = len(query_terms & chunk_terms)
            rerank_score = match.combined_score + (overlap / max(len(query_terms), 1))
            reranked.append(
                ChunkSearchMatch(
                    id=match.id,
                    pdf_id=match.pdf_id,
                    chunk_index=match.chunk_index,
                    page_start=match.page_start,
                    page_end=match.page_end,
                    text=match.text,
                    section_path=match.section_path,
                    block_types=match.block_types,
                    vector_score=match.vector_score,
                    keyword_score=match.keyword_score,
                    combined_score=match.combined_score,
                    rerank_score=rerank_score,
                )
            )
        return sorted(reranked, key=lambda item: item.rerank_score or 0, reverse=True)[:limit]

    def _terms(self, text: str) -> list[str]:
        return [term.lower() for term in re.findall(r"[A-Za-z0-9]+", text) if len(term) > 2]


class TransformerReranker:
    def __init__(self, model_name: str) -> None:
        from sentence_transformers import CrossEncoder

        self.model = CrossEncoder(model_name)

    def rerank(self, question: str, matches: list[ChunkSearchMatch], limit: int) -> list[ChunkSearchMatch]:
        if not matches:
            return []

        pairs = [(question, match.text) for match in matches]
        scores = self.model.predict(pairs).tolist()

        reranked: list[ChunkSearchMatch] = []
        for match, score in zip(matches, scores):
            reranked.append(
                ChunkSearchMatch(
                    id=match.id,
                    pdf_id=match.pdf_id,
                    chunk_index=match.chunk_index,
                    page_start=match.page_start,
                    page_end=match.page_end,
                    text=match.text,
                    section_path=match.section_path,
                    block_types=match.block_types,
                    vector_score=match.vector_score,
                    keyword_score=match.keyword_score,
                    combined_score=match.combined_score,
                    rerank_score=float(score),
                )
            )
        return sorted(reranked, key=lambda item: item.rerank_score or 0, reverse=True)[:limit]
