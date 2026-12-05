"""
Pydantic Schemas for Open Banking API Gateway & Developer Portal
Strictly enforces Open Banking standard payloads, envelope formats, and error models.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid

# --- Standard Open Banking Error Schema ---
class ErrorResponseModel(BaseModel):
    Code: str = Field(..., example="OBEX.Field.Missing")
    Id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    Message: str = Field(..., example="Required field is missing or invalid.")
    Path: str = Field(default="Root", example="Data.Initiation")
    Url: str = Field(default="https://developer.meridianbank.example/errors/OBEX.Field.Missing")

# --- Envelope Models ---
class LinksModel(BaseModel):
    Self: str
    First: Optional[str] = None
    Prev: Optional[str] = None
    Next: Optional[str] = None
    Last: Optional[str] = None

class MetaModel(BaseModel):
    TotalPages: int = 1
    TotalRecords: int = 1
    FirstAvailableDateTime: Optional[str] = None
    LastAvailableDateTime: Optional[str] = None

# --- Consent Models ---
class ConsentDataInput(BaseModel):
    Permissions: List[str]
    ExpirationDateTime: Optional[str] = None
    TransactionFromDateTime: Optional[str] = None
    TransactionToDateTime: Optional[str] = None

class CreateConsentRequest(BaseModel):
    Data: ConsentDataInput
    Risk: Dict[str, Any] = Field(default_factory=dict)

class ConsentResourceModel(BaseModel):
    ConsentId: str
    Status: str
    StatusUpdateDateTime: str
    CreationDateTime: str
    Permissions: List[str]
    ExpirationDateTime: Optional[str] = None
    TransactionFromDateTime: Optional[str] = None
    TransactionToDateTime: Optional[str] = None
    AuthorisedAccounts: Optional[List[str]] = None

class ConsentResponseModel(BaseModel):
    Data: ConsentResourceModel
    Links: LinksModel
    Meta: MetaModel

# --- Payments Models ---
class InstructedAmountModel(BaseModel):
    Amount: str
    Currency: str

class AccountIdentModel(BaseModel):
    SchemeName: str
    Identification: str
    Name: Optional[str] = None

class RemittanceInfoModel(BaseModel):
    Reference: Optional[str] = None
    Unstructured: Optional[str] = None

class RiskModel(BaseModel):
    PaymentContextCode: Optional[str] = "BillPayment"
    MerchantCategoryCode: Optional[str] = None
    MerchantCustomerIdentification: Optional[str] = None
    DeliveryAddress: Optional[Dict[str, Any]] = None

class DomesticPaymentInitiationModel(BaseModel):
    InstructionIdentification: Optional[str] = None
    EndToEndIdentification: Optional[str] = None
    InstructedAmount: InstructedAmountModel
    DebtorAccount: Optional[AccountIdentModel] = None
    CreditorAccount: AccountIdentModel
    RemittanceInformation: Optional[RemittanceInfoModel] = None

class CreateDomesticPaymentConsentRequest(BaseModel):
    Data: Dict[str, Any]
    Risk: Optional[RiskModel] = Field(default_factory=RiskModel)

class CreateDomesticPaymentRequest(BaseModel):
    Data: Dict[str, Any]
    Risk: Optional[RiskModel] = Field(default_factory=RiskModel)

class CreateInternationalPaymentConsentRequest(BaseModel):
    Data: Dict[str, Any]
    Risk: Optional[RiskModel] = Field(default_factory=RiskModel)

class CreateInternationalPaymentRequest(BaseModel):
    Data: Dict[str, Any]
    Risk: Optional[RiskModel] = Field(default_factory=RiskModel)

# --- Events Models ---
class CreateEventSubscriptionRequest(BaseModel):
    Data: Dict[str, Any]

class PollEventsRequest(BaseModel):
    maxEvents: Optional[int] = 10
    ack: Optional[List[str]] = Field(default_factory=list)

# --- OAuth / Auth Models ---
class PARRequestModel(BaseModel):
    client_id: str
    response_type: str = "code"
    redirect_uri: str
    scope: str
    code_challenge: str
    code_challenge_method: str = "S256"
    state: str
    consent_id: Optional[str] = None

class TokenExchangeRequestModel(BaseModel):
    grant_type: str
    client_id: str
    code: Optional[str] = None
    redirect_uri: Optional[str] = None
    code_verifier: Optional[str] = None
    refresh_token: Optional[str] = None
    client_secret: Optional[str] = None
