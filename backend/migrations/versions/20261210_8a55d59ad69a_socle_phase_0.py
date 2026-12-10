"""Socle de la phase 0 : couches 1 à 3 et journal.

Revision ID: 8a55d59ad69a
Revises: 
Create Date: 2026-12-10 08:19:04.093343

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

import app.db.types


# revision identifiers, used by Alembic.
revision: str = '8a55d59ad69a'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('audit_log',
    sa.Column('entity_type', sa.String(length=64), nullable=False),
    sa.Column('entity_id', sa.Uuid(), nullable=False),
    sa.Column('action', sa.String(length=64), nullable=False),
    sa.Column('before', sa.JSON(), nullable=True),
    sa.Column('after', sa.JSON(), nullable=True),
    sa.Column('actor', sa.Enum('user', 'system', 'ai', name='actor', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_audit_log'))
    )
    with op.batch_alter_table('audit_log', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_audit_log_at'), ['at'], unique=False)
        batch_op.create_index('ix_audit_log_entity', ['entity_type', 'entity_id'], unique=False)

    op.create_table('document_groups',
    sa.Column('title', sa.String(length=300), nullable=False),
    sa.Column('canonical_document_id', sa.Uuid(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_document_groups'))
    )
    op.create_table('import_batches',
    sa.Column('status', sa.Enum('pending', 'running', 'completed', 'completed_with_errors', name='import_batch_status', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('started_at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.Column('finished_at', app.db.types.UTCDateTime(timezone=True), nullable=True),
    sa.Column('counts', sa.JSON(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_import_batches'))
    )
    op.create_table('jobs',
    sa.Column('kind', sa.String(length=64), nullable=False),
    sa.Column('payload', sa.JSON(), nullable=False),
    sa.Column('status', sa.Enum('pending', 'running', 'succeeded', 'failed', name='job_status', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('attempts', sa.Integer(), nullable=False),
    sa.Column('max_attempts', sa.Integer(), nullable=False),
    sa.Column('run_after', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.Column('locked_at', app.db.types.UTCDateTime(timezone=True), nullable=True),
    sa.Column('locked_by', sa.String(length=128), nullable=True),
    sa.Column('last_error', sa.Text(), nullable=True),
    sa.Column('result', sa.JSON(), nullable=True),
    sa.Column('finished_at', app.db.types.UTCDateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.CheckConstraint('attempts >= 0', name=op.f('ck_jobs_attempts_positive')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_jobs'))
    )
    with op.batch_alter_table('jobs', schema=None) as batch_op:
        batch_op.create_index('ix_jobs_status_run_after', ['status', 'run_after'], unique=False)

    op.create_table('semesters',
    sa.Column('code', sa.String(length=16), nullable=False),
    sa.Column('label', sa.String(length=120), nullable=False),
    sa.Column('academic_year', sa.String(length=16), nullable=True),
    sa.Column('order', sa.Integer(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_semesters')),
    sa.UniqueConstraint('code', name=op.f('uq_semesters_code'))
    )
    op.create_table('source_files',
    sa.Column('sha256', sa.String(length=64), nullable=False),
    sa.Column('size_bytes', sa.BigInteger(), nullable=False),
    sa.Column('mime_type', sa.String(length=127), nullable=False),
    sa.Column('extension', sa.String(length=16), nullable=False),
    sa.Column('storage_key', sa.String(length=255), nullable=False),
    sa.Column('page_count', sa.Integer(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.CheckConstraint('length(sha256) = 64', name=op.f('ck_source_files_sha256_length')),
    sa.CheckConstraint('size_bytes >= 0', name=op.f('ck_source_files_size_positive')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_source_files')),
    sa.UniqueConstraint('storage_key', name=op.f('uq_source_files_storage_key'))
    )
    with op.batch_alter_table('source_files', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_source_files_sha256'), ['sha256'], unique=True)

    op.create_table('subjects',
    sa.Column('semester_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('short_name', sa.String(length=60), nullable=True),
    sa.Column('code', sa.String(length=32), nullable=True),
    sa.Column('credits', sa.Integer(), nullable=True),
    sa.Column('order', sa.Integer(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.ForeignKeyConstraint(['semester_id'], ['semesters.id'], name=op.f('fk_subjects_semester_id_semesters'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_subjects')),
    sa.UniqueConstraint('semester_id', 'name', name=op.f('uq_subjects_semester_id_name'))
    )
    with op.batch_alter_table('subjects', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_subjects_semester_id'), ['semester_id'], unique=False)

    op.create_table('chapters',
    sa.Column('subject_id', sa.Uuid(), nullable=False),
    sa.Column('number', sa.Integer(), nullable=True),
    sa.Column('title', sa.String(length=300), nullable=False),
    sa.Column('origin', sa.Enum('syllabus', 'detected', 'manual', name='chapter_origin', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('expected', sa.Boolean(), nullable=False),
    sa.Column('order', sa.Integer(), nullable=False),
    sa.Column('validation_status', sa.Enum('draft', 'pending_review', 'validated', 'rejected', name='validation_status', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.ForeignKeyConstraint(['subject_id'], ['subjects.id'], name=op.f('fk_chapters_subject_id_subjects'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_chapters'))
    )
    with op.batch_alter_table('chapters', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_chapters_subject_id'), ['subject_id'], unique=False)

    op.create_table('documents',
    sa.Column('source_file_id', sa.Uuid(), nullable=False),
    sa.Column('group_id', sa.Uuid(), nullable=True),
    sa.Column('version_number', sa.Integer(), nullable=False),
    sa.Column('supersedes_id', sa.Uuid(), nullable=True),
    sa.Column('title', sa.String(length=300), nullable=False),
    sa.Column('original_filename', sa.String(length=255), nullable=False),
    sa.Column('origin', sa.Enum('upload', 'claude_doc_export', 'project_folder', name='document_origin', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('origin_ref', sa.String(length=1000), nullable=True),
    sa.Column('doc_type', sa.Enum('course', 'exercises', 'solutions', 'summary', 'study_plan', 'syllabus', 'exam', 'other', name='document_type', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('authority', sa.Enum('official', 'claude_authored', 'personal', 'unknown', name='source_authority', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('status', sa.Enum('imported', 'extracting', 'extracted', 'in_review', 'validated', 'failed', 'superseded', 'archived', name='document_status', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('semester_id', sa.Uuid(), nullable=True),
    sa.Column('subject_id', sa.Uuid(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('imported_at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.Column('created_at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.CheckConstraint('version_number >= 1', name=op.f('ck_documents_version_positive')),
    sa.ForeignKeyConstraint(['group_id'], ['document_groups.id'], name=op.f('fk_documents_group_id_document_groups'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['semester_id'], ['semesters.id'], name=op.f('fk_documents_semester_id_semesters'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['source_file_id'], ['source_files.id'], name=op.f('fk_documents_source_file_id_source_files'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['subject_id'], ['subjects.id'], name=op.f('fk_documents_subject_id_subjects'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['supersedes_id'], ['documents.id'], name=op.f('fk_documents_supersedes_id_documents'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_documents'))
    )
    with op.batch_alter_table('documents', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_documents_group_id'), ['group_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_documents_semester_id'), ['semester_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_documents_source_file_id'), ['source_file_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_documents_status'), ['status'], unique=False)
        batch_op.create_index(batch_op.f('ix_documents_subject_id'), ['subject_id'], unique=False)

    # Clé étrangère circulaire (groupes ↔ documents) : créée après les deux tables.
    with op.batch_alter_table('document_groups', schema=None) as batch_op:
        batch_op.create_foreign_key(batch_op.f('fk_document_groups_canonical_document_id_documents'), 'documents', ['canonical_document_id'], ['id'], ondelete='SET NULL')

    op.create_table('classifications',
    sa.Column('target_type', sa.Enum('document', 'segment', 'exercise', 'content_block', name='classification_target', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('target_id', sa.Uuid(), nullable=False),
    sa.Column('semester_id', sa.Uuid(), nullable=True),
    sa.Column('subject_id', sa.Uuid(), nullable=True),
    sa.Column('chapter_id', sa.Uuid(), nullable=True),
    sa.Column('content_type', sa.String(length=32), nullable=True),
    sa.Column('method', sa.Enum('rule', 'profile', 'ai', 'manual', name='classification_method', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('confidence', sa.Float(), nullable=False),
    sa.Column('evidence', sa.JSON(), nullable=False),
    sa.Column('status', sa.Enum('proposed', 'validated', 'rejected', name='classification_status', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('decided_at', app.db.types.UTCDateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.CheckConstraint('confidence >= 0 AND confidence <= 1', name=op.f('ck_classifications_confidence_range')),
    sa.ForeignKeyConstraint(['chapter_id'], ['chapters.id'], name=op.f('fk_classifications_chapter_id_chapters'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['semester_id'], ['semesters.id'], name=op.f('fk_classifications_semester_id_semesters'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['subject_id'], ['subjects.id'], name=op.f('fk_classifications_subject_id_subjects'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_classifications'))
    )
    with op.batch_alter_table('classifications', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_classifications_status'), ['status'], unique=False)
        batch_op.create_index('ix_classifications_target', ['target_type', 'target_id'], unique=False)

    op.create_table('extraction_runs',
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('extractor_name', sa.String(length=64), nullable=False),
    sa.Column('extractor_version', sa.String(length=32), nullable=False),
    sa.Column('profile_name', sa.String(length=64), nullable=True),
    sa.Column('options', sa.JSON(), nullable=False),
    sa.Column('status', sa.Enum('pending', 'running', 'succeeded', 'failed', name='extraction_status', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('started_at', app.db.types.UTCDateTime(timezone=True), nullable=True),
    sa.Column('finished_at', app.db.types.UTCDateTime(timezone=True), nullable=True),
    sa.Column('stats', sa.JSON(), nullable=False),
    sa.Column('quality_score', sa.Float(), nullable=True),
    sa.Column('is_current', sa.Boolean(), nullable=False),
    sa.Column('validated_at', app.db.types.UTCDateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.CheckConstraint('quality_score IS NULL OR (quality_score >= 0 AND quality_score <= 1)', name=op.f('ck_extraction_runs_quality_score_range')),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_extraction_runs_document_id_documents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_extraction_runs'))
    )
    with op.batch_alter_table('extraction_runs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_extraction_runs_document_id'), ['document_id'], unique=False)
        batch_op.create_index('uq_extraction_runs_current_per_document', ['document_id'], unique=True, sqlite_where=sa.text('is_current = 1'), postgresql_where=sa.text('is_current'))

    op.create_table('import_items',
    sa.Column('batch_id', sa.Uuid(), nullable=False),
    sa.Column('original_filename', sa.String(length=255), nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=True),
    sa.Column('outcome', sa.Enum('new', 'exact_duplicate', 'probable_duplicate', 'new_version', 'rejected', 'failed', name='import_outcome', native_enum=False, create_constraint=True, length=32), nullable=True),
    sa.Column('document_id', sa.Uuid(), nullable=True),
    sa.Column('message', sa.Text(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['batch_id'], ['import_batches.id'], name=op.f('fk_import_items_batch_id_import_batches'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_import_items_document_id_documents'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_import_items'))
    )
    with op.batch_alter_table('import_items', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_import_items_batch_id'), ['batch_id'], unique=False)

    op.create_table('segments',
    sa.Column('run_id', sa.Uuid(), nullable=False),
    sa.Column('order_index', sa.Integer(), nullable=False),
    sa.Column('kind', sa.Enum('heading', 'paragraph', 'list', 'table', 'code', 'formula', 'image', 'caption', 'other', name='segment_kind', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('level', sa.Integer(), nullable=True),
    sa.Column('text_raw', sa.Text(), nullable=False),
    sa.Column('text_norm', sa.Text(), nullable=False),
    sa.Column('content_rich', sa.Text(), nullable=True),
    sa.Column('code_language', sa.String(length=32), nullable=True),
    sa.Column('locator', sa.JSON(), nullable=False),
    sa.Column('confidence', sa.Float(), nullable=False),
    sa.Column('flags', sa.JSON(), nullable=False),
    sa.Column('text_hash', sa.String(length=64), nullable=False),
    sa.Column('simhash', sa.String(length=16), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.CheckConstraint('confidence >= 0 AND confidence <= 1', name=op.f('ck_segments_confidence_range')),
    sa.ForeignKeyConstraint(['run_id'], ['extraction_runs.id'], name=op.f('fk_segments_run_id_extraction_runs'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_segments')),
    sa.UniqueConstraint('run_id', 'order_index', name=op.f('uq_segments_run_id_order_index'))
    )
    with op.batch_alter_table('segments', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_segments_run_id'), ['run_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_segments_text_hash'), ['text_hash'], unique=False)

    op.create_table('extraction_issues',
    sa.Column('run_id', sa.Uuid(), nullable=False),
    sa.Column('segment_id', sa.Uuid(), nullable=True),
    sa.Column('severity', sa.Enum('info', 'warning', 'error', name='issue_severity', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('code', sa.Enum('empty_page', 'low_ocr_confidence', 'uncertain_table', 'unrecognized_formula', 'math_unicode', 'encoding', 'image_not_described', 'code_to_check', 'page_not_covered', 'protected', 'truncated', 'unrecognized_structure', name='issue_code', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('message', sa.Text(), nullable=False),
    sa.Column('locator', sa.JSON(), nullable=False),
    sa.Column('status', sa.Enum('open', 'fixed', 'accepted', 'ignored', name='issue_status', native_enum=False, create_constraint=True, length=32), nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('resolved_at', app.db.types.UTCDateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['run_id'], ['extraction_runs.id'], name=op.f('fk_extraction_issues_run_id_extraction_runs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['segment_id'], ['segments.id'], name=op.f('fk_extraction_issues_segment_id_segments'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_extraction_issues'))
    )
    with op.batch_alter_table('extraction_issues', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_extraction_issues_run_id'), ['run_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_extraction_issues_status'), ['status'], unique=False)

    op.create_table('segment_corrections',
    sa.Column('segment_id', sa.Uuid(), nullable=False),
    sa.Column('corrected_text', sa.Text(), nullable=False),
    sa.Column('corrected_rich', sa.Text(), nullable=True),
    sa.Column('reason', sa.Text(), nullable=True),
    sa.Column('superseded_by_id', sa.Uuid(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', app.db.types.UTCDateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['segment_id'], ['segments.id'], name=op.f('fk_segment_corrections_segment_id_segments'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['superseded_by_id'], ['segment_corrections.id'], name=op.f('fk_segment_corrections_superseded_by_id_segment_corrections'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_segment_corrections'))
    )
    with op.batch_alter_table('segment_corrections', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_segment_corrections_segment_id'), ['segment_id'], unique=False)



def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('segment_corrections', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_segment_corrections_segment_id'))

    op.drop_table('segment_corrections')
    with op.batch_alter_table('extraction_issues', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_extraction_issues_status'))
        batch_op.drop_index(batch_op.f('ix_extraction_issues_run_id'))

    op.drop_table('extraction_issues')
    with op.batch_alter_table('segments', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_segments_text_hash'))
        batch_op.drop_index(batch_op.f('ix_segments_run_id'))

    op.drop_table('segments')
    with op.batch_alter_table('import_items', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_import_items_batch_id'))

    op.drop_table('import_items')
    with op.batch_alter_table('extraction_runs', schema=None) as batch_op:
        batch_op.drop_index('uq_extraction_runs_current_per_document', sqlite_where=sa.text('is_current = 1'), postgresql_where=sa.text('is_current'))
        batch_op.drop_index(batch_op.f('ix_extraction_runs_document_id'))

    op.drop_table('extraction_runs')
    with op.batch_alter_table('classifications', schema=None) as batch_op:
        batch_op.drop_index('ix_classifications_target')
        batch_op.drop_index(batch_op.f('ix_classifications_status'))

    op.drop_table('classifications')
    with op.batch_alter_table('document_groups', schema=None) as batch_op:
        batch_op.drop_constraint(batch_op.f('fk_document_groups_canonical_document_id_documents'), type_='foreignkey')

    with op.batch_alter_table('documents', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_documents_subject_id'))
        batch_op.drop_index(batch_op.f('ix_documents_status'))
        batch_op.drop_index(batch_op.f('ix_documents_source_file_id'))
        batch_op.drop_index(batch_op.f('ix_documents_semester_id'))
        batch_op.drop_index(batch_op.f('ix_documents_group_id'))

    op.drop_table('documents')
    with op.batch_alter_table('chapters', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_chapters_subject_id'))

    op.drop_table('chapters')
    with op.batch_alter_table('subjects', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_subjects_semester_id'))

    op.drop_table('subjects')
    with op.batch_alter_table('source_files', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_source_files_sha256'))

    op.drop_table('source_files')
    op.drop_table('semesters')
    with op.batch_alter_table('jobs', schema=None) as batch_op:
        batch_op.drop_index('ix_jobs_status_run_after')

    op.drop_table('jobs')
    op.drop_table('import_batches')
    op.drop_table('document_groups')
    with op.batch_alter_table('audit_log', schema=None) as batch_op:
        batch_op.drop_index('ix_audit_log_entity')
        batch_op.drop_index(batch_op.f('ix_audit_log_at'))

    op.drop_table('audit_log')
