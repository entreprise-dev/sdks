"""Response shapes. The API may add fields; keys listed here are the documented ones."""

from collections.abc import Sequence
from typing import Any, Generic, Literal, TypeVar

from typing_extensions import NotRequired, TypedDict

T = TypeVar("T")


class ProvenanceClaim(TypedDict):
    """Which official source a section of the response came from."""

    section: str
    source: str
    source_url: str | None
    collected_at: str


class ResponseMeta(TypedDict, total=False):
    request_id: str
    generation_id: str | None  # version of the corpus that answered
    latency_ms: float
    partial: bool  # true when a live source missed its time budget
    provenance: list[ProvenanceClaim]
    total: int  # on paginated lists: every item that matches the filters
    truncated: bool  # on paginated lists: true when more items follow this page
    next_cursor: str | None  # pass it back as `cursor` to read the next page


class BodaccListParams(TypedDict, total=False):
    limit: int  # default 100, maximum 500
    cursor: str | None  # opaque `meta.next_cursor` of the previous page
    famille: str | None  # `collective`, `dpc`, `creation`, `modification`, `vente`, `radiation`...
    date_min: str | None  # earliest publication date, `YYYY-MM-DD`
    date_max: str | None


class ApiResponse(TypedDict, Generic[T]):
    data: T
    meta: ResponseMeta


class ProspectionFilters(TypedDict, total=False):
    q: str
    search_mode: Literal["exact", "prefix", "typo", "auto"]
    naf: Sequence[str]
    naf25: Sequence[str]
    departments: Sequence[str]
    postal_codes: Sequence[str]
    communes: Sequence[str]
    employee_bands: Sequence[str]
    legal_categories: Sequence[str]
    status: Literal["A", "C"]
    legal_entities_only: bool
    creation_year_min: int
    creation_year_max: int
    ess: bool
    mission: bool
    employer: bool
    hq_employer: bool


class ExportParams(ProspectionFilters, total=False):
    max_rows: int  # 1 to 100 000, the default


class SearchParams(ProspectionFilters, total=False):
    page: int
    per_page: int
    cursor: str
    facets: bool
    include_cards: bool


class CompanyCard(TypedDict):
    siren: str
    denomination: str
    sigle: str
    enseigne: list[str]
    nom: str
    state: str
    revision: str
    activity: str
    naf2: str
    naf25: str
    category: str
    legal: bool
    band: str
    hq_employer: str
    employer: str
    ess: str
    mission: str
    year: NotRequired[int | None]
    dept: str
    postal: str
    commune: str
    diffusion: NotRequired[str]  # absent when publicly diffusible
    nic_siege: NotRequired[str]
    date_creation: NotRequired[str]
    adresse_siege: NotRequired[str]
    annee_effectif: NotRequired[int]
    prenom_usuel: NotRequired[str]


class OutreachCompany(TypedDict):
    """An active legal entity without a known opt-out, with the evidence to keep on file."""

    siren: str
    company_name: str
    legal_category: str
    naf_code: str | None
    naf_label: str | None
    department: str | None
    postal_code: str | None
    commune: str | None
    employee_band: str | None
    creation_date: str | None
    jurisdiction: str
    subscriber_type: str
    subscriber_evidence: str
    source_url: str


class Establishment(TypedDict):
    siret: str
    siege: bool
    etat_administratif: NotRequired[str | None]
    date_creation: NotRequired[str | None]
    date_fermeture: NotRequired[str | None]
    nom_commercial: NotRequired[str | None]
    code_naf: NotRequired[str | None]
    libelle_code_naf: NotRequired[str | None]
    naf_nomenclature: NotRequired[str | None]
    code_naf_2025: NotRequired[str | None]
    tranche_effectif: NotRequired[str | None]
    annee_effectif: NotRequired[int | None]
    etablissement_employeur: NotRequired[bool | None]
    adresse_ligne_1: NotRequired[str | None]
    adresse_ligne_2: NotRequired[str | None]
    code_postal: NotRequired[str | None]
    ville: NotRequired[str | None]
    code_commune: NotRequired[str | None]
    departement: NotRequired[str | None]
    pays: NotRequired[str | None]


class Director(TypedDict):
    personne_morale: bool
    qualite: NotRequired[str | None]
    nom: NotRequired[str | None]
    prenom: NotRequired[str | None]
    prenom_usuel: NotRequired[str | None]
    nom_complet: NotRequired[str | None]
    siren: NotRequired[str | None]
    denomination: NotRequired[str | None]
    date_prise_de_poste: NotRequired[str | None]


class FinancialAccount(TypedDict):
    annee: int
    date_cloture_exercice: NotRequired[str | None]
    date_depot: NotRequired[str | None]
    duree_exercice: NotRequired[int | None]
    type_comptes: NotRequired[str | None]
    confidentialite: NotRequired[bool | None]
    confidentialite_compte_de_resultat: NotRequired[bool | None]
    chiffre_affaires: NotRequired[float | None]
    resultat: NotRequired[float | None]
    effectif: NotRequired[int | None]
    # Financial ratios are extra top-level keys.


class BodaccDepot(TypedDict, total=False):
    """Annual accounts filing."""

    date_cloture: str  # fiscal year end, `YYYY-MM-DD`
    type_depot: str
    descriptif: str
    confidentiel: bool


class BodaccParty(TypedDict, total=False):
    """Seller or buyer of a business."""

    denomination: str
    siren: str


class BodaccVente(TypedDict, total=False):
    """Sale or transfer of a business."""

    categorie: str
    origine_fonds: str
    prix_euros: int
    devise: str
    date_acte: str
    publicite_legale: str
    opposition: str
    vendeurs: list[BodaccParty]
    acquereurs: list[BodaccParty]


class BodaccRef(TypedDict, total=False):
    """Earlier notice that this one corrects or cancels."""

    publication: str
    numero_parution: str
    date_parution: str
    numero_annonce: str


class BodaccNotice(TypedDict):
    id: str
    numero_parution: NotRequired[str | None]
    numero_annonce: NotRequired[str | None]
    date_parution: NotRequired[str | None]
    famille: NotRequired[str | None]
    type_avis: NotRequired[str | None]
    tribunal: NotRequired[str | None]
    nature_jugement: NotRequired[str | None]
    date_jugement: NotRequired[str | None]
    contenu: NotRequired[str | None]
    url: NotRequired[str | None]
    famille_jugement: NotRequired[str]
    type_jugement: NotRequired[str]
    depot: NotRequired[BodaccDepot]
    vente: NotRequired[BodaccVente]
    modification: NotRequired[str]
    date_cessation_activite: NotRequired[str]
    date_debut_activite: NotRequired[str]
    avis_precedent: NotRequired[BodaccRef]
    annule_par: NotRequired[str]  # id of the later notice that cancels this one


class FacetBucket(TypedDict):
    value: str
    count: int


class FacetBuckets(TypedDict):
    naf: list[FacetBucket]
    naf25: list[FacetBucket]
    departments: list[FacetBucket]
    employee_bands: list[FacetBucket]
    legal_categories: list[FacetBucket]
    status: list[FacetBucket]
    creation_years: list[FacetBucket]


class SearchResponse(TypedDict):
    total: int
    page: int
    per_page: int
    next_cursor: str | None
    sirens: list[str]
    cards: NotRequired[list[CompanyCard]]
    facets: NotRequired[FacetBuckets]


class ConventionCollective(TypedDict):
    """Collective agreement."""

    idcc: str
    nom: str | None


class Confidentiality(TypedDict):
    state: Literal["public", "public_balance_sheet_only", "restricted", "unknown"]
    code: NotRequired[int]


class CompanyDocument(TypedDict):
    id: str
    kind: Literal["statuts", "acte", "comptes_annuels", "avis_sirene", "fiche_synthese", "other"]
    type_document: str
    nom: str | None
    date_document: str | None
    date_depot: str | None
    confidentiality: Confidentiality
    deleted: bool
    source_updated_at: str | None
    verified_at: str | None


class DownloadableDocument(CompanyDocument):
    download_token: str | None  # None when the PDF is not public


class FreshnessInfo(TypedDict):
    corpus_generation: str | None
    corpus_date: str | None
    enriched_at: str | None
    stale: bool
    partial: bool


class CompanyProfile(TypedDict, total=False):
    siren: str
    denomination: str | None
    sigle: str | None
    categorie_juridique: str | None
    forme_juridique: str | None
    etat_administratif: str | None
    date_creation: str | None
    date_cessation: str | None
    diffusion_status: str | None  # "P": partially diffusible, the identity is redacted
    code_naf: str | None
    libelle_code_naf: str | None
    code_naf_2025: str | None
    objet_social: str | None
    tranche_effectif: str | None
    effectif: str | None
    effectif_min: int | None
    effectif_max: int | None
    entreprise_employeuse: bool | None
    economie_sociale_solidaire: bool | None
    societe_a_mission: bool | None
    capital: float | None
    devise_capital: str | None
    greffe: str | None
    numero_rcs: str | None
    statut_rcs: str | None
    numero_tva_intracommunautaire: str | None
    siege: Establishment | None
    etablissements: list[Establishment]
    etablissements_count: int
    etablissements_truncated: bool
    dirigeants: list[Director]
    finances: list[FinancialAccount]
    procedures_collectives: list[BodaccNotice]
    conventions_collectives: list[ConventionCollective]
    documents: list[CompanyDocument]
    source_freshness: FreshnessInfo


class HealthSignals(TypedDict):
    status: Literal["active", "distressed", "ceased", "unknown"]
    age_years: int | None
    has_collective_procedure: bool
    collective_procedures_count: int
    latest_collective_date: str | None
    latest_collective_nature: str | None
    bodacc_notices_count: int


class FinancialSignals(TypedDict):
    """Figures are null when the accounts are confidential."""

    latest_fiscal_year: int | None
    public_years_count: int
    confidential_years_count: int
    revenue_eur: float | None
    net_income_eur: float | None
    revenue_growth_yoy_pct: float | None
    net_margin_pct: float | None
    is_profitable: bool | None
    accounts_confidential: bool


class GovernanceSignals(TypedDict):
    is_legal_entity: bool | None
    directors_count: int
    has_recent_director_change_12m: bool
    latest_director_appointment: str | None
    capital_eur: float | None


class WorkforceSignals(TypedDict):
    is_employer: bool | None
    employee_band: str | None
    employees_min: int | None
    employees_max: int | None
    establishments_count: int


class ComplianceSignals(TypedDict):
    is_diffusible: bool
    commercial_opt_out: bool | None
    tva_number: str | None
    is_ess: bool | None
    is_societe_a_mission: bool | None
    conventions_collectives_count: int


class DocumentSignals(TypedDict):
    total_public_documents: int
    has_statuts: bool
    has_annual_accounts: bool
    latest_filing_date: str | None


class CompanySignals(TypedDict):
    siren: str
    health: HealthSignals
    financials: FinancialSignals
    governance: GovernanceSignals
    workforce: WorkforceSignals
    compliance: ComplianceSignals
    documents: DocumentSignals
    freshness: FreshnessInfo


class CourtDecision(TypedDict):
    id: str
    jurisdiction: str | None
    chamber: str | None
    number: str | None
    ecli: str | None
    decision_date: str | None
    solution: str | None
    publication: list[str]
    summary: str | None
    themes: list[str]
    url: str


class CourtDecisionsPage(TypedDict):
    total: int
    page: int
    page_size: int
    query_used: str
    decisions: list[CourtDecision]


WebhookEvent = Literal[
    "company.ceased",
    "company.collective_procedure",
    "company.director_changed",
    "company.financials_filed",
    "company.document_filed",
    "company.capital_changed",
    "*",
]


class Webhook(TypedDict):
    id: str
    url: str
    event_types: list[str]
    active: bool
    created_at: str


class CreatedWebhook(Webhook):
    signing_secret: str


class Watch(TypedDict):
    siren: str
    denomination: str | None
    webhook_id: str | None
    email_to: str | None
    created_at: str


class BulkWatchResult(TypedDict):
    added: list[str]
    # Already watched this way, or absent from the registry.
    skipped: list[str]
    invalid: list[str]


AlertEventType = Literal[
    "creation",
    "procedure_collective",
    "cession_fonds",
    "director_changed",
    "status_changed",
    "capital_changed",
]
AlertChannel = Literal["webhook", "email"]
AlertFrequency = Literal["realtime", "daily"]


class CreateAlertParams(TypedDict):
    name: str
    event_types: Sequence[AlertEventType]
    # "webhook" needs `webhook_id` only, "email" needs `email_to` only.
    channel_type: AlertChannel
    webhook_id: NotRequired[str]
    email_to: NotRequired[str]
    # Filters are cumulative: set at least one, or `wildcard` to follow every company.
    naf_prefixes: NotRequired[Sequence[str]]
    departements: NotRequired[Sequence[str]]
    capital_min_euros: NotRequired[int]
    wildcard: NotRequired[bool]
    # Defaults to "realtime" for a webhook, "daily" for an email.
    frequency: NotRequired[AlertFrequency]


class SavedAlert(TypedDict):
    id: str
    name: str
    event_types: list[AlertEventType]
    naf_prefixes: list[str]
    departements: list[str]
    capital_min_euros: int | None
    channel_type: AlertChannel
    webhook_id: NotRequired[str]
    email_to: NotRequired[str]
    frequency: AlertFrequency
    active: bool
    created_at: str
    last_matched_at: str | None


class AlertDelivery(TypedDict):
    """One company that matched an alert."""

    id: int
    siren: str
    event_type: AlertEventType
    channel_type: AlertChannel
    status: str
    attempts: int
    last_error: str | None
    payload: dict[str, Any]
    created_at: str
    delivered_at: str | None


class Deleted(TypedDict):
    deleted: Literal[True]


class UsageCounter(TypedDict):
    used: int
    limit: int


class AccountUsage(TypedDict):
    email: str
    plan: Literal["free", "starter", "pro", "scale"]
    period_end: str  # first day of the next month, when the counters restart
    calls: UsageCounter
    exports: UsageCounter  # exported rows


# Pappers mixes booleans and 0/1 across routes.
PappersBoolean = bool | Literal[0, 1]


class PappersEntreprise(TypedDict, total=False):
    siren: str
    siren_formate: str | None
    nom_entreprise: str | None
    denomination: str | None
    personne_morale: PappersBoolean | None
    categorie_juridique: str | None
    forme_juridique: str | None
    code_naf: str | None
    libelle_code_naf: str | None
    date_creation: str | None
    entreprise_cessee: PappersBoolean | None
    entreprise_employeuse: PappersBoolean | None
    tranche_effectif: str | None
    capital: float | None
    numero_tva_intracommunautaire: str | None
    siege: dict[str, Any] | None
    etablissement: dict[str, Any]
    etablissements: list[dict[str, Any]] | None
    representants: list[dict[str, Any]] | None
    finances: list[dict[str, Any]] | None
    publications_bodacc: list[dict[str, Any]] | None
    procedures_collectives: list[dict[str, Any]] | None


class PappersRecherche(TypedDict):
    resultats: list[PappersEntreprise]
    total: NotRequired[int]
    page: NotRequired[int]
    curseurSuivant: NotRequired[str]


class PappersSuggestions(TypedDict, total=False):
    resultats_nom_entreprise: list[PappersEntreprise]
    resultats_denomination: list[PappersEntreprise]
    resultats_siren: list[PappersEntreprise]
    resultats_siret: list[PappersEntreprise]


class PappersSuiviJetons(TypedDict):
    jetons_abonnement: int
    jetons_abonnement_utilises: int
    jetons_pay_as_you_go_restants: int
    jetons_utilises: int
    jetons_restants: int


class PappersDirectorsParams(TypedDict, total=False):
    siren: str  # instead of the names
    q: str
    nom_dirigeant: str
    prenom_dirigeant: str
    page: int
    par_page: int


class PappersPublicationsParams(TypedDict, total=False):
    q: str
    siren: str
    type_publication: str
    date_publication_min: str  # YYYY-MM-DD, like date_publication_max
    date_publication_max: str
    page: int
    par_page: int


class PappersDirigeant(TypedDict, total=False):
    personne_morale: PappersBoolean | None
    qualite: str | None
    qualites: list[str] | None
    nom: str | None
    prenom: str | None
    nom_complet: str | None
    date_de_naissance_rgpd: str | None  # YYYY-MM: the exact birth date is never served
    nationalite: str | None
    siren: str | None  # legal entities only, like denomination
    denomination: str | None
    nb_entreprises_total: int | None
    entreprises: list[PappersEntreprise] | None


class PappersPublicationCompany(TypedDict):  # deprecated: use PappersPublication["entreprise"]
    siren: str
    nom_entreprise: NotRequired[str | None]


class PappersPublication(TypedDict):
    siren: str
    type: str | None
    date: str | None
    contenu: str
    entreprise: PappersEntreprise


class PappersColonne(TypedDict):
    libelle: str
    valeur: int | None


class PappersLiasse(TypedDict):
    code: str
    libelle: str | None
    colonnes: list[PappersColonne]


class PappersSection(TypedDict):
    libelle: str
    liasses: list[PappersLiasse]


class PappersCompteAnnuel(TypedDict, total=False):
    date_depot: str | None
    date_cloture: str | None
    type_comptes: str | None
    libelle_type_comptes: str | None
    confidentialite: bool | None  # True on a confidential filing, whose figures are withheld
    sections: list[PappersSection]
    ratios: dict[str, float | None]


class PappersDocumentsParams(TypedDict, total=False):
    date_depot_document_min: str
    date_depot_document_max: str
    page: int
    par_page: int


class PappersTitre(TypedDict):
    type: str | None
    decision: str | None


class PappersDocument(TypedDict):
    type: Literal["acte", "comptes"]
    token: str | None  # None when the filing cannot be downloaded
    date_depot: str | None
    titres: list[PappersTitre]
    mentions: list[Any]
    entreprise: PappersEntreprise


class PappersAssociation(TypedDict, total=False):
    id_association: str
    denomination: str | None
    siren: str | None
    siret: str | None
    objet: str | None
    date_creation: str | None
    position_activite: str | None


class PappersPage(TypedDict, Generic[T]):
    resultats: list[T]
    total: int
    page: int
