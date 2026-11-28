"""Core persistence models for the side-by-side Loans domain."""

from .core import (
    LoanChangeLog,
    LoanLicense,
    LoanNumberSequence,
    LoanPolicySnapshot,
    LoanSeries,
    PawnCollateralItem,
    PawnCollateralCustodyEvent,
    PawnLoan,
    PawnLoanEvent,
    PawnLoanApprovalSnapshot,
    PawnLoanDisbursalSnapshot,
    PawnLoanInterestAccrual,
    PawnLoanInterestAccrualLine,
    PawnLoanRepaymentAllocationLine,
    PawnLoanPrincipalClosingLine,
    PawnLoanPrincipalOpeningLine,
    PawnLoanEconomicPolicy,
    PawnLoanFeePolicy,
    PawnMetalInterestRatePolicy,
    PawnLoanNotice,
    PawnLoanAuction,
    PawnLoanAuctionItem,
    PawnLoanAuctionReversal,
    PawnLoanRenewal,
    PawnLoanRenewalReversal,
    PawnLoanRelease,
    PawnLoanReleaseItem,
    PawnLoanReleaseReversal,
    current_tenant_workspace_id,
)
from .documents import (
    LoanDocumentAsset,
    LoanDocumentIssue,
    LoanDocumentLayout,
    LoanDocumentLayoutAssignment,
    LoanDocumentLayoutRevision,
    LoanDocumentPrintProfile,
    LoanDocumentPrintProfileAssignment,
    LoanDocumentPrintProfileRevision,
)
from .funding import (
    FundingLoan,
    FundingLoanCancellation,
    FundingLoanDraftCollateral,
    FundingLoanDraftTerms,
    FundingLoanEvent,
    FundingLoanSequence,
    FundingLoanTermsSnapshot,
    FundingPledge,
    FundingPledgeItem,
    FundingPledgeReversal,
    FundingReturn,
    FundingReturnItem,
    FundingReturnReversal,
)
from .regulatory import LoanLicenseRevision
from .media import PawnCollateralLabelIssue, PawnCollateralPhoto
from .storage import PawnCollateralStorageMovement, PawnStorageLocation
from .verification import (
    PawnPhysicalVerificationExpectation,
    PawnPhysicalVerificationObservation,
    PawnPhysicalVerificationResolution,
    PawnPhysicalVerificationSession,
)
from .operational_notices import LoanOperationalNotice
from .statutory import StatutoryAuctionNotice, StatutoryNoticeEvidence
from .products import LoanProduct, LoanProductVersion
from .obligations import (
    ObligationAllocation,
    RepaymentObligation,
    RepaymentScheduleChange,
    RepaymentScheduleChangeKind,
    RepaymentScheduleVersion,
)

__all__ = [
    "LoanChangeLog",
    "LoanLicense",
    "LoanNumberSequence",
    "LoanPolicySnapshot",
    "LoanSeries",
    "PawnCollateralItem",
    "PawnCollateralCustodyEvent",
    "PawnLoan",
    "PawnLoanEvent",
    "PawnLoanApprovalSnapshot",
    "PawnLoanDisbursalSnapshot",
    "PawnLoanInterestAccrual",
    "PawnLoanInterestAccrualLine",
    "PawnLoanRepaymentAllocationLine",
    "PawnLoanPrincipalClosingLine",
    "PawnLoanPrincipalOpeningLine",
    "PawnLoanEconomicPolicy",
    "PawnLoanFeePolicy",
    "PawnMetalInterestRatePolicy",
    "PawnLoanNotice",
    "PawnLoanAuction",
    "PawnLoanAuctionItem",
    "PawnLoanAuctionReversal",
    "PawnLoanRenewal",
    "PawnLoanRenewalReversal",
    "PawnLoanRelease",
    "PawnLoanReleaseItem",
    "PawnLoanReleaseReversal",
    "current_tenant_workspace_id",
    "LoanDocumentAsset",
    "LoanDocumentIssue",
    "LoanDocumentLayout",
    "LoanDocumentLayoutAssignment",
    "LoanDocumentLayoutRevision",
    "LoanDocumentPrintProfile",
    "LoanDocumentPrintProfileAssignment",
    "LoanDocumentPrintProfileRevision",
    "FundingLoan",
    "FundingLoanCancellation",
    "FundingLoanDraftCollateral",
    "FundingLoanDraftTerms",
    "FundingLoanEvent",
    "FundingLoanSequence",
    "FundingLoanTermsSnapshot",
    "FundingPledge",
    "FundingPledgeItem",
    "FundingPledgeReversal",
    "FundingReturn",
    "FundingReturnItem",
    "FundingReturnReversal",
    "LoanLicenseRevision",
    "PawnCollateralLabelIssue",
    "PawnCollateralPhoto",
    "PawnCollateralStorageMovement",
    "PawnStorageLocation",
    "PawnPhysicalVerificationExpectation",
    "PawnPhysicalVerificationObservation",
    "PawnPhysicalVerificationResolution",
    "PawnPhysicalVerificationSession",
    "LoanOperationalNotice",
    "LoanProduct",
    "LoanProductVersion",
    "LoanRiskAlert",
    "ObligationAllocation",
    "RepaymentObligation",
    "RepaymentScheduleChange",
    "RepaymentScheduleChangeKind",
    "RepaymentScheduleVersion",
]
from .appraisals import CollateralAppraisal
from .communication import PawnLoanCommunicationConsent, PawnLoanCommunicationPolicy
from .monitoring import LoanMonitoringPolicy
from .risk import LoanRiskAlert, LoanRiskEvent, LoanRiskSnapshot

__all__.append("PawnLoanCommunicationConsent")
__all__.append("PawnLoanCommunicationPolicy")

from .release_batch import (
    PawnReleaseBatch,
    PawnReleaseBatchLine,
    PaperClosureTransition,
)
from .origination import (
    LoanOriginationSettings,
    LoanEntryPreference,
    PawnLendingSettings,
)

__all__ += ["PawnReleaseBatch", "PawnReleaseBatchLine"]

from .history import HistoricalLoanImport
from .pledge_book import PledgeBook, PledgeBookReview, PledgeBookBatch, PledgeBookEntry
from .auctioneer_handover import AuctioneerHandover, AuctioneerHandoverRevision
from .khata import KhataSeries, KhataAccount, KhataAgreementRevision
from .khata import KhataSeriesStatusChange

__all__.append("KhataSeriesStatusChange")
from .khata import KhataInterestPeriod, KhataInterestSegment, KhataInterestAllocation
from .khata import KhataCollateralSelection

__all__.append("KhataCollateralSelection")
__all__.extend(
    ["KhataInterestPeriod", "KhataInterestSegment", "KhataInterestAllocation"]
)
from .khata import (
    KhataPolicyRevision,
    KhataOperation,
    KhataCollateralItem,
    KhataCollateralValuation,
    KhataCollateralPhoto,
)

__all__.extend(
    [
        "KhataPolicyRevision",
        "KhataOperation",
        "KhataCollateralItem",
        "KhataCollateralValuation",
        "KhataCollateralPhoto",
    ]
)
__all__.extend(["KhataSeries", "KhataAccount", "KhataAgreementRevision"])
__all__.append("HistoricalLoanImport")
from .archive import HistoricalLoanEvidence, HistoricalLoanAttachment

__all__.extend(["HistoricalLoanEvidence", "HistoricalLoanAttachment"])

from .khata import KhataDocumentIssue

__all__.append("KhataDocumentIssue")
from .transaction_review import LoanTransactionReview

__all__.append("LoanTransactionReview")
from .paper_backlog import PaperBacklogCheckpoint
from .pledge_book_report import PledgeBookReportJob

__all__.append("PaperBacklogCheckpoint")
__all__.append("PledgeBookReportJob")

from .loan_report import LoanReportJob
from .current_state import PawnLoanCurrentBalance, PawnLoanPayment

__all__.append("LoanReportJob")
__all__.append("PawnLoanCurrentBalance")
__all__.append("PawnLoanPayment")
