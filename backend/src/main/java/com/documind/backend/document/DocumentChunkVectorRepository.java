package com.documind.backend.document;

import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import org.springframework.stereotype.Repository;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.stream.Collectors;

@Repository
public class DocumentChunkVectorRepository {

    @PersistenceContext
    private EntityManager entityManager;

    public void insertChunkWithEmbedding(
            UUID id,
            UUID documentId,
            UUID workspaceId,
            int chunkIndex,
            String content,
            Integer tokenCount,
            Integer pageNumber,
            Integer pageStart,
            Integer pageEnd,
            Integer startOffset,
            Integer endOffset,
            List<Double> embedding,
            String embeddingModel,
            String embeddingModelRevision
    ) {
        String vectorLiteral = toPgVectorLiteral(embedding);
        entityManager.createNativeQuery("""
                INSERT INTO document_chunks (
                    id, document_id, workspace_id, chunk_index, content, token_count,
                    page_number, page_start, page_end, start_offset, end_offset,
                    embedding, embedding_model, embedding_model_revision, created_at
                ) VALUES (
                    :id, :documentId, :workspaceId, :chunkIndex, :content, :tokenCount,
                    :pageNumber, :pageStart, :pageEnd, :startOffset, :endOffset,
                    CAST(:embedding AS vector), :embeddingModel, :embeddingModelRevision, :createdAt
                )
                """)
                .setParameter("id", id)
                .setParameter("documentId", documentId)
                .setParameter("workspaceId", workspaceId)
                .setParameter("chunkIndex", chunkIndex)
                .setParameter("content", content)
                .setParameter("tokenCount", tokenCount)
                .setParameter("pageNumber", pageNumber)
                .setParameter("pageStart", pageStart)
                .setParameter("pageEnd", pageEnd)
                .setParameter("startOffset", startOffset)
                .setParameter("endOffset", endOffset)
                .setParameter("embedding", vectorLiteral)
                .setParameter("embeddingModel", embeddingModel)
                .setParameter("embeddingModelRevision", embeddingModelRevision)
                .setParameter("createdAt", Timestamp.from(Instant.now()))
                .executeUpdate();
    }

    @SuppressWarnings("unchecked")
    public List<SemanticChunkHit> searchSimilarChunks(
            UUID workspaceId,
            List<Double> queryEmbedding,
            int topK,
            List<UUID> documentIds
    ) {
        String vectorLiteral = toPgVectorLiteral(queryEmbedding);
        boolean filterByDocs = documentIds != null && !documentIds.isEmpty();

        String sql = """
                SELECT
                    c.id,
                    c.document_id,
                    d.filename,
                    c.chunk_index,
                    c.page_number,
                    c.page_start,
                    c.page_end,
                    c.content,
                    1.0 - (c.embedding <=> CAST(:queryVec AS vector)) AS similarity
                FROM document_chunks c
                JOIN documents d ON d.id = c.document_id AND d.workspace_id = c.workspace_id
                WHERE c.workspace_id = :workspaceId
                  AND d.status = 'READY'
                  AND c.embedding IS NOT NULL
                """
                + (filterByDocs ? " AND c.document_id IN (:documentIds) " : "")
                + """
                ORDER BY c.embedding <=> CAST(:queryVec AS vector) ASC
                LIMIT :topK
                """;

        var query = entityManager.createNativeQuery(sql)
                .setParameter("workspaceId", workspaceId)
                .setParameter("queryVec", vectorLiteral)
                .setParameter("topK", topK);

        if (filterByDocs) {
            query.setParameter("documentIds", documentIds);
        }

        return mapHitRows(query.getResultList());
    }

    @SuppressWarnings("unchecked")
    public List<SemanticChunkHit> searchHybridChunks(
            UUID workspaceId,
            String queryText,
            List<Double> queryEmbedding,
            int topK,
            List<UUID> documentIds
    ) {
        if (queryText == null || queryText.isBlank()) {
            return searchSimilarChunks(workspaceId, queryEmbedding, topK, documentIds);
        }
        String vectorLiteral = toPgVectorLiteral(queryEmbedding);
        boolean filterByDocs = documentIds != null && !documentIds.isEmpty();
        String docFilter = filterByDocs ? " AND c.document_id IN (:documentIds) " : "";
        int candidateLimit = Math.max(topK * 3, 20);

        String sql = """
                WITH dense AS (
                    SELECT
                        c.id,
                        1.0 - (c.embedding <=> CAST(:queryVec AS vector)) AS dense_score,
                        ROW_NUMBER() OVER (ORDER BY c.embedding <=> CAST(:queryVec AS vector) ASC) AS dense_rank
                    FROM document_chunks c
                    JOIN documents d ON d.id = c.document_id AND d.workspace_id = c.workspace_id
                    WHERE c.workspace_id = :workspaceId
                      AND d.status = 'READY'
                      AND c.embedding IS NOT NULL
                """ + docFilter + """
                    ORDER BY c.embedding <=> CAST(:queryVec AS vector) ASC
                    LIMIT :candidateLimit
                ),
                lexical AS (
                    SELECT
                        c.id,
                        ts_rank_cd(to_tsvector('english', c.content), websearch_to_tsquery('english', :queryText)) AS fts_score,
                        ROW_NUMBER() OVER (
                            ORDER BY ts_rank_cd(to_tsvector('english', c.content), websearch_to_tsquery('english', :queryText)) DESC
                        ) AS fts_rank
                    FROM document_chunks c
                    JOIN documents d ON d.id = c.document_id AND d.workspace_id = c.workspace_id
                    WHERE c.workspace_id = :workspaceId
                      AND d.status = 'READY'
                      AND to_tsvector('english', c.content) @@ websearch_to_tsquery('english', :queryText)
                """ + docFilter + """
                    ORDER BY fts_score DESC
                    LIMIT :candidateLimit
                ),
                fused AS (
                    SELECT
                        COALESCE(dense.id, lexical.id) AS chunk_id,
                        COALESCE(dense.dense_score, 0.0) AS dense_score,
                        (COALESCE(1.0 / (60.0 + dense.dense_rank), 0.0) + COALESCE(1.0 / (60.0 + lexical.fts_rank), 0.0)) AS rrf_score
                    FROM dense
                    FULL OUTER JOIN lexical ON dense.id = lexical.id
                )
                SELECT
                    c.id,
                    c.document_id,
                    d.filename,
                    c.chunk_index,
                    c.page_number,
                    c.page_start,
                    c.page_end,
                    c.content,
                    LEAST(1.0, GREATEST(fused.dense_score, fused.rrf_score * 30.0)) AS similarity
                FROM fused
                JOIN document_chunks c ON c.id = fused.chunk_id AND c.workspace_id = :workspaceId
                JOIN documents d ON d.id = c.document_id AND d.workspace_id = c.workspace_id
                ORDER BY fused.rrf_score DESC, fused.dense_score DESC
                LIMIT :topK
                """;

        var query = entityManager.createNativeQuery(sql)
                .setParameter("workspaceId", workspaceId)
                .setParameter("queryVec", vectorLiteral)
                .setParameter("queryText", queryText.trim())
                .setParameter("candidateLimit", candidateLimit)
                .setParameter("topK", topK);

        if (filterByDocs) {
            query.setParameter("documentIds", documentIds);
        }

        return mapHitRows(query.getResultList());
    }

    private List<SemanticChunkHit> mapHitRows(List<Object[]> rows) {
        List<SemanticChunkHit> results = new ArrayList<>(rows.size());
        for (Object[] row : rows) {
            results.add(new SemanticChunkHit(
                    (UUID) row[0],
                    (UUID) row[1],
                    (String) row[2],
                    ((Number) row[3]).intValue(),
                    row[4] != null ? ((Number) row[4]).intValue() : null,
                    row[5] != null ? ((Number) row[5]).intValue() : null,
                    row[6] != null ? ((Number) row[6]).intValue() : null,
                    (String) row[7],
                    ((Number) row[8]).doubleValue()
            ));
        }
        return results;
    }

    public static String toPgVectorLiteral(List<Double> values) {
        if (values == null || values.isEmpty()) {
            return null;
        }
        return values.stream()
                .map(v -> Float.toString(v.floatValue()))
                .collect(Collectors.joining(",", "[", "]"));
    }

    public record SemanticChunkHit(
            UUID chunkId,
            UUID documentId,
            String documentFilename,
            int chunkIndex,
            Integer pageNumber,
            Integer pageStart,
            Integer pageEnd,
            String content,
            double similarityScore
    ) {}
}