from django.urls import path
from .web.document_layout_setup import document_layout_delete_draft
from .web.print_profile_setup import document_print_profile_delete_draft
from .web.loan_documents import current_state_payment_receipt_pdf

from apps.tenant_apps.loans import views, browse
from apps.tenant_apps.loans.web import (
    workflow,
    release_batches,
    paper_closures,
    closing,
    current_state_actions,
)
from apps.tenant_apps.loans.web import paper_backlog
from apps.tenant_apps.loans.web.directory_actions import selected_action
from apps.tenant_apps.loans.web.series_reservations import reserve_register
from apps.tenant_apps.loans.web.loan_corrections import correction_review
from apps.tenant_apps.loans.web.mistaken_closures import (
    correction as mistaken_closure_correction,
)
from apps.tenant_apps.loans.web.draft_replacement import replacement
from apps.tenant_apps.loans.web.collateral_corrections import collateral_correction
from apps.tenant_apps.loans.web.recorded_borrower_corrections import borrower_correction
from apps.tenant_apps.loans.web.pawn_draft_actions import (
    pawn_collateral_photo_delete,
    pawn_draft_amounts,
)
from apps.tenant_apps.loans.web.appraisal import collateral_appraisal_suggestion
from apps.tenant_apps.loans.web.rate_readiness import pawn_valuation_readiness
from apps.tenant_apps.loans.web.reappraisal import collateral_reappraisal
from apps.tenant_apps.loans.web.ticket_template_activation import ticket_template_use
from apps.tenant_apps.loans.web.ticket_workflows import (
    ticket_alignment,
    ticket_workflow_export,
    ticket_workflow_import,
)
from apps.tenant_apps.loans.web.ticket_setup import (
    ticket_setup,
    ticket_setup_sample,
    ticket_setup_customize,
)
from apps.tenant_apps.loans.web.ticket_starters import (
    ticket_starter_library,
    ticket_starter_sample,
    ticket_starter_download,
)
from apps.tenant_apps.loans.web.borrower_search import loan_borrower_autocomplete
from apps.tenant_apps.loans.web.valuation_review import review_updated_valuation
from apps.tenant_apps.loans.web.origination import (
    origination_settings,
    borrower_outstanding,
)
from apps.tenant_apps.loans.web.counter_work import overdue_payments
from apps.tenant_apps.loans.web.rate_impact import live_rate_impact
from apps.tenant_apps.loans.web import statutory_notices
from apps.tenant_apps.loans.web.loan_collateral_label import loan_collateral_label
from apps.tenant_apps.loans.web import pledge_book
from apps.tenant_apps.loans.web import pledge_books
from apps.tenant_apps.loans.web import loan_report_jobs
from apps.tenant_apps.loans.web import auctioneer_handover
from apps.tenant_apps.loans.web.interest_help import interest_policy_help

from apps.tenant_apps.loans.web import khata_views
from apps.tenant_apps.loans.web import khata_workflows
from apps.tenant_apps.loans.web import khata_labels
from apps.tenant_apps.loans.web import khata_items
from apps.tenant_apps.loans.web import khata_draft
from apps.tenant_apps.loans.web import khata_series
from apps.tenant_apps.loans.web import (
    khata_reports,
    recorded_corrections,
    recorded_batch_corrections,
)
from apps.tenant_apps.loans.web import recorded_servicing
from apps.tenant_apps.loans.web import transaction_reviews
from apps.tenant_apps.loans.web import terminal_admission
from apps.tenant_apps.loans.web import portable_documents

app_name = "loans"

urlpatterns = [
    path(
        "current/<int:pk>/edit/", current_state_actions.edit, name="current_state_edit"
    ),
    path("current/new/", current_state_actions.create, name="current_state_create"),
    path(
        "current/<int:pk>/", current_state_actions.detail, name="current_state_detail"
    ),
    path(
        "current/<int:pk>/cancel-issuance/",
        current_state_actions.cancel_issuance,
        name="current_state_cancel_issuance",
    ),
    path(
        "current/<int:pk>/payments/<int:payment_pk>/void/",
        current_state_actions.void_payment,
        name="current_state_payment_void",
    ),
    path(
        "current/<int:pk>/payments/<int:payment_pk>/receipt.pdf",
        current_state_payment_receipt_pdf,
        name="current_state_payment_receipt",
    ),
    path(
        "internal/<int:pk>/correct-mistaken-closure/",
        mistaken_closure_correction,
        name="pawn_loan_correct_mistaken_closure",
    ),
    path(
        "internal/selected-action/", selected_action, name="pawn_loan_selected_action"
    ),
    path(
        "internal/<int:pk>/agreement/correct/",
        recorded_corrections.contract_correction,
        name="pawn_agreement_correct",
    ),
    path(
        "pawn/<int:pk>/source-documents/<int:index>.pdf",
        portable_documents.source_document,
        name="pawn_source_document",
    ),
    path("khata/", khata_views.index, name="khata_list"),
    path("khata/collections/", khata_views.collections, name="khata_collections"),
    path("khata/reports/", khata_reports.reports, name="khata_reports"),
    path("khata/draft-estimate/", khata_draft.estimate, name="khata_draft_estimate"),
    path("khata/new/", khata_workflows.operate, name="khata_new"),
    path("khata/setup/", khata_workflows.setup, name="khata_setup"),
    path(
        "khata/setup/series/<int:pk>/status/",
        khata_series.status,
        name="khata_series_status",
    ),
    path("khata/export/", khata_workflows.export, name="khata_export"),
    path("khata/readiness/", khata_labels.readiness, name="khata_readiness"),
    path("khata/<int:pk>/labels/", khata_labels.labels, name="khata_labels"),
    path("khata/<int:pk>/collateral/", khata_items.browse, name="khata_collateral"),
    path(
        "khata/items/<uuid:public_id>/scan/",
        khata_labels.item_scan,
        name="khata_item_scan",
    ),
    path(
        "khata/accounts/<uuid:public_id>/scan/",
        khata_labels.account_scan,
        name="khata_account_scan",
    ),
    path(
        "khata/<int:pk>/actions/<slug:action>/",
        khata_workflows.operate,
        name="khata_action",
    ),
    path(
        "khata/<int:pk>/photos/<int:photo_pk>/",
        khata_workflows.photo,
        name="khata_photo",
    ),
    path("khata/<int:pk>/", khata_views.detail, name="khata_detail"),
    path(
        "khata/<int:pk>/events/<int:operation_pk>/",
        khata_views.event,
        name="khata_event",
    ),
    path(
        "khata/<int:pk>/documents/<int:issue_pk>/",
        khata_views.download,
        name="khata_document",
    ),
    path("setup/economics/help/", interest_policy_help, name="interest_policy_help"),
    path(
        "statutory/auctioneer-lists/",
        auctioneer_handover.index,
        name="auctioneer_handovers",
    ),
    path(
        "statutory/auctioneer-lists/<int:handover_pk>/",
        auctioneer_handover.detail,
        name="auctioneer_handover_detail",
    ),
    path(
        "statutory/auctioneer-lists/<int:handover_pk>/versions/<int:revision_pk>/",
        auctioneer_handover.export,
        name="auctioneer_handover_export",
    ),
    path("statutory/pledge-book/", pledge_book.preview, name="pledge_book_preview"),
    path(
        "statutory/pledge-book/download/",
        pledge_book.snapshot_download,
        name="pledge_book_snapshot_download",
    ),
    path(
        "statutory/pledge-book/prepare/",
        pledge_book.prepare,
        name="pledge_book_prepare",
    ),
    path(
        "statutory/pledge-book/reports/<uuid:public_id>/",
        pledge_book.report_status,
        name="pledge_book_report_status",
    ),
    path(
        "statutory/pledge-book/reports/<uuid:public_id>/download/",
        pledge_book.report_download,
        name="pledge_book_report_download",
    ),
    path("statutory/books/", pledge_books.books, name="pledge_books"),
    path(
        "statutory/books/<int:book_pk>/", pledge_books.detail, name="pledge_book_detail"
    ),
    path(
        "statutory/books/<int:book_pk>/review/<int:loan_pk>/",
        pledge_books.review,
        name="pledge_book_review",
    ),
    path(
        "statutory/books/<int:book_pk>/batch/<int:batch_pk>.pdf",
        pledge_books.download,
        name="pledge_book_download",
    ),
    path(
        "statutory/books/<int:book_pk>/activity/",
        pledge_books.activity,
        name="pledge_book_activity",
    ),
    path("statutory/", statutory_notices.guide, name="statutory_guide"),
    path(
        "internal/auctions/<int:auction_pk>/statutory/",
        statutory_notices.detail,
        name="statutory_auction_notice",
    ),
    path(
        "internal/auctions/<int:auction_pk>/statutory/catalogue.pdf",
        statutory_notices.download,
        name="statutory_auction_catalogue",
    ),
    path(
        "internal/auctions/<int:auction_pk>/statutory/evidence/<int:evidence_pk>/",
        statutory_notices.download,
        name="statutory_auction_evidence",
    ),
    path("overdue-payments/", overdue_payments, name="overdue_payments"),
    path("monitoring/rate-impact/", live_rate_impact, name="live_rate_impact"),
    path("setup/loan-entry/", origination_settings, name="origination_settings"),
    path(
        "record-closed-position/",
        terminal_admission.record,
        name="pawn_loan_record_closed_position",
    ),
    path(
        "internal/borrower-outstanding/",
        borrower_outstanding,
        name="borrower_outstanding",
    ),
    path(
        "internal/<int:pk>/review-updated-valuation/",
        review_updated_valuation,
        name="pawn_loan_review_updated_valuation",
    ),
    path(
        "internal/<int:pk>/record-earlier-payout/",
        workflow.pawn_loan_record_earlier_payout,
        name="pawn_loan_record_earlier_payout",
    ),
    path(
        "internal/<int:pk>/record-completed-payout/",
        workflow.pawn_loan_record_completed_payout,
        name="pawn_loan_record_completed_payout",
    ),
    path(
        "internal/<int:pk>/correct-origination/",
        workflow.pawn_loan_correct_origination,
        name="pawn_loan_correct_origination",
    ),
    path(
        "internal/<int:pk>/correct-paper-history/",
        recorded_corrections.correction,
        name="pawn_loan_correct_paper_history",
    ),
    path(
        "internal/<int:pk>/review-transactions/",
        transaction_reviews.review_transactions,
        name="pawn_loan_review_transactions",
    ),
    path("releases/close/", closing.create, name="loan_closing_create"),
    path("releases/paper/new/", paper_closures.create, name="paper_closure_create"),
    path("paper-backlog/", paper_backlog.backlog, name="paper_backlog"),
    path(
        "paper-backlog/review/", paper_backlog.batch_review, name="paper_batch_review"
    ),
    path(
        "recovery-backup/", paper_backlog.recovery_backup, name="pawn_recovery_backup"
    ),
    path("releases/paper/guide/", paper_closures.guide, name="paper_closure_guide"),
    path(
        "releases/paper/settings/",
        paper_closures.settings,
        name="paper_closure_settings",
    ),
    path(
        "releases/paper/<int:batch_pk>.csv",
        paper_closures.batch_csv,
        name="paper_closure_csv",
    ),
    path(
        "internal/borrowers/search/",
        loan_borrower_autocomplete,
        name="loan_borrower_autocomplete",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/use/",
        ticket_template_use,
        name="ticket_template_use",
    ),
    path(
        "internal/<int:pk>/collateral/<int:item_pk>/reappraise/",
        collateral_reappraisal,
        name="collateral_reappraisal",
    ),
    path(
        "internal/valuation-readiness/",
        pawn_valuation_readiness,
        name="pawn_valuation_readiness",
    ),
    path("internal/draft-amounts/", pawn_draft_amounts, name="pawn_draft_amounts"),
    path("releases/batch/new/", release_batches.create, name="release_batch_create"),
    path("releases/batch/search/", release_batches.search, name="release_batch_search"),
    path("releases/batch/", release_batches.history, name="release_batch_list"),
    path(
        "releases/batch/<int:batch_pk>/",
        release_batches.detail,
        name="release_batch_detail",
    ),
    path(
        "releases/batch/<int:batch_pk>/correct-history/",
        recorded_batch_corrections.correction,
        name="release_batch_correct_history",
    ),
    path(
        "internal/<int:pk>/collateral/<int:item_pk>/photos/<int:photo_pk>/delete/",
        pawn_collateral_photo_delete,
        name="pawn_collateral_photo_delete",
    ),
    path("collateral/", browse.collateral_list, name="pawn_collateral_list"),
    path(
        "collateral/metrics/", browse.collateral_metrics, name="pawn_collateral_metrics"
    ),
    path("releases/", browse.release_list, name="pawn_release_list"),
    path(
        "releases/<int:release_pk>/", browse.release_detail, name="pawn_release_detail"
    ),
    path(
        "releases/<int:release_pk>/correct/",
        browse.correct_release,
        name="pawn_release_correct",
    ),
    path(
        "internal/appraisal-suggestion/",
        collateral_appraisal_suggestion,
        name="collateral_appraisal_suggestion",
    ),
    path(
        "setup/workflow/",
        workflow.loan_workflow_settings,
        name="loan_workflow_settings",
    ),
    path(
        "internal/<int:pk>/review-disburse/",
        workflow.pawn_loan_review_disburse,
        name="pawn_loan_review_disburse",
    ),
    path("internal/", views.pawn_loan_list, name="pawn_loan_list"),
    path("internal/reports/", views.pawn_loan_reports, name="pawn_loan_reports"),
    path(
        "internal/reports/prepare/",
        loan_report_jobs.prepare,
        name="loan_report_prepare",
    ),
    path(
        "internal/reports/prepared/<uuid:public_id>/",
        loan_report_jobs.status,
        name="loan_report_status",
    ),
    path(
        "internal/reports/prepared/<uuid:public_id>/<str:export_format>/",
        loan_report_jobs.download,
        name="loan_report_download",
    ),
    path(
        "internal/reports/export/<str:section>.<str:export_format>",
        views.pawn_loan_report_export,
        name="pawn_loan_report_export",
    ),
    path(
        "internal/reports/party/<int:party_pk>/",
        views.pawn_party_statement,
        name="pawn_party_statement",
    ),
    path(
        "internal/reports/party/<int:party_pk>/<str:export_format>/",
        views.pawn_party_statement,
        name="pawn_party_statement_export",
    ),
    path(
        "internal/releases/<int:release_pk>/memo.pdf",
        views.pawn_release_memo_pdf,
        name="pawn_release_memo_pdf",
    ),
    path(
        "internal/releases/<int:release_pk>/form-h.pdf",
        views.pawn_form_h_pdf,
        name="pawn_form_h_pdf",
    ),
    path("internal/create/", views.pawn_loan_create, name="pawn_loan_create"),
    path("internal/<int:pk>/", views.pawn_loan_detail, name="pawn_loan_detail"),
    path(
        "internal/<int:pk>/ticket.pdf",
        views.pawn_loan_ticket_pdf,
        name="pawn_loan_ticket_pdf",
    ),
    path(
        "internal/<int:pk>/ticket-preview.pdf",
        views.pawn_loan_ticket_preview,
        name="pawn_loan_ticket_preview",
    ),
    path(
        "internal/<int:pk>/imported-ticket-preview.pdf",
        views.pawn_imported_ticket_preview,
        name="pawn_imported_ticket_preview",
    ),
    path(
        "internal/<int:pk>/imported-ticket-copy.pdf",
        views.pawn_imported_ticket_copy,
        name="pawn_imported_ticket_copy",
    ),
    path(
        "internal/<int:pk>/kfs-schedule.pdf",
        views.pawn_loan_kfs_schedule_pdf,
        name="pawn_loan_kfs_schedule_pdf",
    ),
    path(
        "internal/<int:pk>/events/<int:event_pk>/receipt.pdf",
        views.pawn_repayment_receipt_pdf,
        name="pawn_repayment_receipt_pdf",
    ),
    path("internal/<int:pk>/edit/", views.pawn_loan_update, name="pawn_loan_update"),
    path("internal/<int:pk>/split/", views.pawn_loan_split, name="pawn_loan_split"),
    path(
        "internal/<int:pk>/collateral/<int:item_pk>/photos/add/",
        views.pawn_collateral_photo_add,
        name="pawn_collateral_photo_add",
    ),
    path(
        "internal/<int:pk>/collateral/<int:item_pk>/photos/<int:photo_pk>/",
        views.pawn_collateral_photo_document,
        name="pawn_collateral_photo_document",
    ),
    path(
        "internal/<int:pk>/collateral/<int:item_pk>/label.pdf",
        views.pawn_collateral_label_pdf,
        name="pawn_collateral_label_pdf",
    ),
    path(
        "internal/<int:pk>/collateral/label.pdf",
        loan_collateral_label,
        name="loan_collateral_label",
    ),
    path(
        "collateral/<uuid:public_id>/scan/",
        views.pawn_collateral_scan,
        name="pawn_collateral_scan",
    ),
    path(
        "internal/<int:pk>/collateral/<int:item_pk>/storage/",
        views.pawn_collateral_storage_transfer,
        name="pawn_collateral_storage_transfer",
    ),
    path(
        "storage/<uuid:public_id>/scan/",
        views.pawn_storage_location_scan,
        name="pawn_storage_location_scan",
    ),
    path(
        "internal/<int:pk>/approve/", views.pawn_loan_approve, name="pawn_loan_approve"
    ),
    path("internal/<int:pk>/reopen/", views.pawn_loan_reopen, name="pawn_loan_reopen"),
    path("internal/<int:pk>/cancel/", views.pawn_loan_cancel, name="pawn_loan_cancel"),
    path(
        "internal/<int:pk>/disburse/",
        views.pawn_loan_disburse,
        name="pawn_loan_disburse",
    ),
    path("internal/<int:pk>/repay/", views.pawn_loan_repay, name="pawn_loan_repay"),
    path("internal/<int:pk>/accrue/", views.pawn_loan_accrue, name="pawn_loan_accrue"),
    path(
        "internal/<int:pk>/capitalize/",
        views.pawn_loan_capitalize,
        name="pawn_loan_capitalize",
    ),
    path(
        "internal/<int:pk>/release/full/",
        views.pawn_loan_release_full,
        name="pawn_loan_release_full",
    ),
    path(
        "internal/<int:pk>/release/partial/",
        views.pawn_loan_release_partial,
        name="pawn_loan_release_partial",
    ),
    path(
        "internal/<int:pk>/events/<int:event_pk>/reverse/",
        views.pawn_loan_reverse_event,
        name="pawn_loan_reverse_event",
    ),
    path(
        "internal/<int:pk>/notices/create/",
        views.pawn_loan_notice_create,
        name="pawn_loan_notice_create",
    ),
    path(
        "internal/<int:pk>/notices/<int:notice_pk>/retry/",
        views.pawn_loan_notice_retry,
        name="pawn_loan_notice_retry",
    ),
    path(
        "internal/<int:pk>/auctions/initiate/",
        views.pawn_loan_auction_initiate,
        name="pawn_loan_auction_initiate",
    ),
    path(
        "internal/auctions/<int:auction_pk>/start/",
        views.pawn_loan_auction_start,
        name="pawn_loan_auction_start",
    ),
    path(
        "internal/auctions/<int:auction_pk>/cancel/",
        views.pawn_loan_auction_cancel,
        name="pawn_loan_auction_cancel",
    ),
    path(
        "internal/auctions/<int:auction_pk>/complete/",
        views.pawn_loan_auction_complete,
        name="pawn_loan_auction_complete",
    ),
    path(
        "internal/auctions/<int:auction_pk>/remittance/",
        views.pawn_loan_auction_remittance,
        name="pawn_loan_auction_remittance",
    ),
    path(
        "internal/auctions/<int:auction_pk>/surplus/",
        views.pawn_loan_auction_surplus,
        name="pawn_loan_auction_surplus",
    ),
    path(
        "internal/auctions/<int:auction_pk>/reverse/",
        views.pawn_loan_auction_reverse,
        name="pawn_loan_auction_reverse",
    ),
    path(
        "internal/auctions/<int:auction_pk>/notice.pdf",
        views.pawn_loan_auction_notice_pdf,
        name="pawn_loan_auction_notice_pdf",
    ),
    path(
        "internal/auctions/<int:auction_pk>/recovery.pdf",
        views.pawn_loan_auction_recovery_pdf,
        name="pawn_loan_auction_recovery_pdf",
    ),
    path("internal/<int:pk>/renew/", views.pawn_loan_renew, name="pawn_loan_renew"),
    path(
        "internal/<int:pk>/record-paper-closure/",
        recorded_servicing.closure,
        name="pawn_loan_record_paper_closure",
    ),
    path(
        "internal/<int:pk>/replace-draft/", replacement, name="pawn_loan_replace_draft"
    ),
    path("internal/<int:pk>/close/", closing.close, name="pawn_loan_close"),
    path(
        "internal/<int:pk>/correct-paper-contract/",
        recorded_corrections.contract_correction,
        name="pawn_loan_correct_paper_contract",
    ),
    path(
        "internal/<int:pk>/correct-paper-borrower/",
        borrower_correction,
        name="pawn_loan_correct_paper_borrower",
    ),
    path(
        "internal/<int:pk>/correct-borrower/",
        borrower_correction,
        name="pawn_loan_correct_borrower",
    ),
    path(
        "internal/<int:pk>/correct/",
        correction_review,
        name="pawn_loan_correction_review",
    ),
    path(
        "internal/<int:pk>/collateral/<int:item_pk>/correct/",
        collateral_correction,
        name="pawn_collateral_correct",
    ),
    path(
        "internal/<int:pk>/correct-paper-closing/",
        recorded_corrections.settlement_facts,
        name="pawn_loan_correct_paper_closing",
    ),
    path(
        "internal/<int:pk>/confirm-paper-handover/",
        recorded_servicing.handover,
        name="pawn_loan_confirm_paper_handover",
    ),
    path(
        "internal/renewals/<int:renewal_pk>/reverse/",
        views.pawn_loan_renewal_reverse,
        name="pawn_loan_renewal_reverse",
    ),
    path(
        "internal/renewals/<int:renewal_pk>/memo.pdf",
        views.pawn_loan_renewal_pdf,
        name="pawn_loan_renewal_pdf",
    ),
    path(
        "internal/<int:pk>/transfer-setup/",
        views.pawn_loan_transfer_setup,
        name="pawn_loan_transfer_setup",
    ),
    path("setup/", views.license_list, name="license_list"),
    path("setup/products/", views.loan_product_list, name="loan_product_list"),
    path(
        "setup/products/seed-defaults/",
        views.loan_product_seed_defaults,
        name="loan_product_seed_defaults",
    ),
    path(
        "setup/products/<int:product_pk>/versions/create/",
        views.loan_product_version_create,
        name="loan_product_version_create",
    ),
    path(
        "setup/products/versions/<int:version_pk>/activate/",
        views.loan_product_version_activate,
        name="loan_product_version_activate",
    ),
    path(
        "setup/products/versions/<int:version_pk>/retire/",
        views.loan_product_version_retire,
        name="loan_product_version_retire",
    ),
    path("setup/economics/", views.pawn_economics_setup, name="pawn_economics_setup"),
    path(
        "setup/operations/",
        views.pawn_operations_console,
        name="pawn_operations_console",
    ),
    path(
        "setup/operations/risk/", views.pawn_risk_portfolio, name="pawn_risk_portfolio"
    ),
    path("setup/operations/risk/guide/", views.pawn_risk_guide, name="pawn_risk_guide"),
    path(
        "setup/operations/risk/refresh/",
        views.pawn_risk_refresh_batch,
        name="pawn_risk_refresh_batch",
    ),
    path(
        "setup/operations/risk/<int:pk>/refresh/",
        views.pawn_risk_refresh_one,
        name="pawn_risk_refresh_one",
    ),
    path(
        "setup/operations/risk/alerts/<int:pk>/borrower-notice/",
        views.pawn_risk_borrower_notice_create,
        name="pawn_risk_borrower_notice_create",
    ),
    path(
        "setup/communication/party/<int:party_pk>/",
        views.pawn_communication_consent,
        name="pawn_communication_consent",
    ),
    path(
        "setup/communication/policy/",
        views.pawn_communication_policy,
        name="pawn_communication_policy",
    ),
    path(
        "setup/operations/runbook/",
        views.pawn_operations_runbook,
        name="pawn_operations_runbook",
    ),
    path(
        "setup/operations/risk/whatsapp-pilot/",
        views.pawn_risk_whatsapp_pilot,
        name="pawn_risk_whatsapp_pilot",
    ),
    path(
        "setup/storage/",
        views.pawn_storage_location_list,
        name="pawn_storage_location_list",
    ),
    path(
        "setup/storage/create/",
        views.pawn_storage_location_create,
        name="pawn_storage_location_create",
    ),
    path(
        "setup/storage/<int:pk>/label.pdf",
        views.pawn_storage_location_label,
        name="pawn_storage_location_label",
    ),
    path(
        "setup/verification/",
        views.pawn_physical_verification_list,
        name="pawn_physical_verification_list",
    ),
    path(
        "setup/verification/<int:pk>/",
        views.pawn_physical_verification_detail,
        name="pawn_physical_verification_detail",
    ),
    path(
        "setup/verification/<int:pk>/complete/",
        views.pawn_physical_verification_complete,
        name="pawn_physical_verification_complete",
    ),
    path(
        "setup/verification/observations/<int:observation_pk>/resolve/",
        views.pawn_physical_verification_resolve,
        name="pawn_physical_verification_resolve",
    ),
    path(
        "setup/verification/observations/<int:observation_pk>/notice/",
        views.pawn_physical_verification_discrepancy_notice,
        name="pawn_physical_verification_discrepancy_notice",
    ),
    path("setup/notices/", views.pawn_loan_notice_list, name="pawn_loan_notice_list"),
    path(
        "setup/notices/<int:notice_pk>/retry/",
        views.operational_notice_retry,
        name="operational_notice_retry",
    ),
    path(
        "setup/funding/",
        views.funding_loan_read_console,
        name="funding_loan_read_console",
    ),
    path(
        "setup/funding/create/",
        views.funding_loan_draft_create,
        name="funding_loan_draft_create",
    ),
    path(
        "setup/funding/<int:pk>/draft/",
        views.funding_loan_draft_inputs,
        name="funding_loan_draft_inputs",
    ),
    path(
        "setup/funding/<int:pk>/activate/",
        views.funding_loan_draft_activate,
        name="funding_loan_draft_activate",
    ),
    path(
        "setup/funding/<int:pk>/repay/",
        views.funding_loan_repayment,
        name="funding_loan_repayment",
    ),
    path(
        "setup/funding/<int:pk>/settlement/",
        views.funding_loan_begin_settlement,
        name="funding_loan_begin_settlement",
    ),
    path(
        "setup/funding/<int:pk>/return/",
        views.funding_loan_return_collateral,
        name="funding_loan_return_collateral",
    ),
    path(
        "setup/funding/<int:pk>/close/",
        views.funding_loan_close,
        name="funding_loan_close",
    ),
    path(
        "setup/funding/<int:pk>/events/<int:event_pk>/reverse/",
        views.funding_loan_reverse_event,
        name="funding_loan_reverse_event",
    ),
    path(
        "setup/funding/<int:pk>/returns/<int:return_pk>/reverse/",
        views.funding_loan_reverse_return,
        name="funding_loan_reverse_return",
    ),
    path(
        "setup/funding/<int:pk>/pledge/reverse/",
        views.funding_loan_reverse_pledge,
        name="funding_loan_reverse_pledge",
    ),
    path(
        "setup/funding/<int:pk>/agreement.pdf",
        views.funding_loan_agreement_pdf,
        name="funding_loan_agreement_pdf",
    ),
    path(
        "setup/funding/<int:pk>/statement.pdf",
        views.funding_loan_statement_pdf,
        name="funding_loan_statement_pdf",
    ),
    path(
        "setup/funding/<int:pk>/events/<int:event_pk>/receipt.pdf",
        views.funding_loan_repayment_receipt_pdf,
        name="funding_loan_repayment_receipt_pdf",
    ),
    path(
        "setup/funding/<int:pk>/returns/<int:return_pk>/receipt.pdf",
        views.funding_loan_return_receipt_pdf,
        name="funding_loan_return_receipt_pdf",
    ),
    path(
        "setup/funding/<int:pk>/cancel/",
        views.funding_loan_draft_cancel,
        name="funding_loan_draft_cancel",
    ),
    path(
        "setup/funding/<int:pk>/",
        views.funding_loan_read_detail,
        name="funding_loan_read_detail",
    ),
    path("setup/documents/", views.document_layout_list, name="document_layout_list"),
    path("setup/documents/ticket/", ticket_setup, name="ticket_setup"),
    path(
        "setup/documents/ticket/examples/",
        ticket_starter_library,
        name="ticket_starter_library",
    ),
    path(
        "setup/documents/ticket/examples/<slug:starter_key>/sample.pdf",
        ticket_starter_sample,
        name="ticket_starter_sample",
    ),
    path(
        "setup/documents/ticket/examples/<slug:starter_key>/workflow.zip",
        ticket_starter_download,
        name="ticket_starter_download",
    ),
    path(
        "setup/documents/ticket/<int:revision_pk>/customize/",
        ticket_setup_customize,
        name="ticket_setup_customize",
    ),
    path(
        "setup/documents/ticket/sample.pdf",
        ticket_setup_sample,
        name="ticket_setup_sample",
    ),
    path(
        "setup/documents/guide/",
        views.document_layout_guide,
        name="document_layout_guide",
    ),
    path(
        "setup/documents/create/",
        views.document_layout_create,
        name="document_layout_create",
    ),
    path(
        "setup/documents/import/",
        views.document_layout_import,
        name="document_layout_import",
    ),
    path(
        "setup/documents/ticket/alignment.pdf",
        ticket_alignment,
        name="ticket_alignment",
    ),
    path(
        "setup/documents/ticket/workflow/import/",
        ticket_workflow_import,
        name="ticket_workflow_import",
    ),
    path(
        "setup/documents/ticket/<int:revision_pk>/workflow.zip",
        ticket_workflow_export,
        name="ticket_workflow_export",
    ),
    path(
        "setup/documents/diagnostics/",
        views.document_layout_diagnostics,
        name="document_layout_diagnostics",
    ),
    path(
        "setup/documents/issues/", views.document_issue_list, name="document_issue_list"
    ),
    path(
        "setup/documents/issues/<int:issue_pk>/",
        views.document_issue_detail,
        name="document_issue_detail",
    ),
    path(
        "setup/documents/issues/<int:issue_pk>/artifact.pdf",
        views.document_issue_artifact,
        name="document_issue_artifact",
    ),
    path(
        "setup/documents/print-profiles/",
        views.document_print_profile_list,
        name="document_print_profile_list",
    ),
    path(
        "setup/documents/print-profiles/create/",
        views.document_print_profile_create,
        name="document_print_profile_create",
    ),
    path(
        "setup/documents/print-profiles/revisions/<int:revision_pk>/",
        views.document_print_profile_detail,
        name="document_print_profile_detail",
    ),
    path(
        "setup/documents/print-profiles/revisions/<int:revision_pk>/update/",
        views.document_print_profile_update,
        name="document_print_profile_update",
    ),
    path(
        "setup/documents/print-profiles/revisions/<int:revision_pk>/clone/",
        views.document_print_profile_clone,
        name="document_print_profile_clone",
    ),
    path(
        "setup/documents/print-profiles/revisions/<int:revision_pk>/publish/",
        views.document_print_profile_publish,
        name="document_print_profile_publish",
    ),
    path(
        "setup/documents/print-profiles/revisions/<int:revision_pk>/assign/",
        views.document_print_profile_assign,
        name="document_print_profile_assign",
    ),
    path(
        "setup/documents/print-profiles/revisions/<int:revision_pk>/delete-draft/",
        document_print_profile_delete_draft,
        name="document_print_profile_delete_draft",
    ),
    path(
        "setup/documents/print-profiles/revisions/<int:revision_pk>/retire/",
        views.document_print_profile_retire,
        name="document_print_profile_retire",
    ),
    path(
        "setup/documents/print-profiles/revisions/<int:revision_pk>/preview.pdf",
        views.document_print_profile_preview,
        name="document_print_profile_preview",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/",
        views.document_layout_detail,
        name="document_layout_detail",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/designer/",
        views.document_layout_designer,
        name="document_layout_designer",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/overlay-designer/",
        views.document_layout_overlay_designer,
        name="document_layout_overlay_designer",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/overlay-background/",
        views.document_layout_overlay_background,
        name="document_layout_overlay_background",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/update/",
        views.document_layout_update,
        name="document_layout_update",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/assets/add/",
        views.document_layout_asset_add,
        name="document_layout_asset_add",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/clone/",
        views.document_layout_clone,
        name="document_layout_clone",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/publish/",
        views.document_layout_publish,
        name="document_layout_publish",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/assign/",
        views.document_layout_assign,
        name="document_layout_assign",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/delete-draft/",
        document_layout_delete_draft,
        name="document_layout_delete_draft",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/retire/",
        views.document_layout_retire,
        name="document_layout_retire",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/preview.pdf",
        views.document_layout_preview,
        name="document_layout_preview",
    ),
    path(
        "setup/documents/revisions/<int:revision_pk>/export.zip",
        views.document_layout_export,
        name="document_layout_export",
    ),
    path("setup/licenses/create/", views.license_create, name="license_create"),
    path(
        "setup/licenses/register.pdf",
        views.license_register_pdf,
        name="license_register_pdf",
    ),
    path("setup/licenses/<int:pk>/", views.license_detail, name="license_detail"),
    path(
        "setup/licenses/<int:pk>/verify/", views.license_verify, name="license_verify"
    ),
    path("setup/licenses/<int:pk>/edit/", views.license_update, name="license_update"),
    path("setup/licenses/<int:pk>/renew/", views.license_renew, name="license_renew"),
    path(
        "setup/licenses/<int:pk>/expiry-notice/",
        views.license_expiry_notice_create,
        name="license_expiry_notice_create",
    ),
    path(
        "setup/licenses/<int:pk>/revisions/<int:revision_pk>/document/",
        views.license_revision_document,
        name="license_revision_document",
    ),
    path(
        "setup/licenses/<int:pk>/expire/", views.license_expire, name="license_expire"
    ),
    path(
        "setup/licenses/<int:pk>/activate/",
        views.license_activate,
        name="license_activate",
    ),
    path(
        "setup/licenses/<int:license_pk>/series/create/",
        views.series_create,
        name="series_create",
    ),
    path("setup/series/<int:pk>/edit/", views.series_update, name="series_update"),
    path(
        "setup/series/<int:pk>/reserve/",
        reserve_register,
        name="series_reserve_register",
    ),
]
