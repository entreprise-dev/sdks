"""Response shapes. The API may add fields; keys listed here are the documented ones."""

from collections.abc import Sequence
from typing import Any, Generic, Literal, TypeVar

from typing_extensions import NotRequired, Required, TypedDict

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


LocalDataSource = Literal[
    "dgfip_local",
    "decp_local",
    "sirene_history_local",
    "gleif_local",
    "compliance_local",
    "inpi_pi_local",
    "unavailable",
]


class LocalDataMeta(ResponseMeta):
    """`meta` of the six local datasets, from `get_properties` to `get_ip`."""

    source: LocalDataSource  # `unavailable`: the register is not loaded, so an empty list proves nothing
    page: int
    per_page: int


class LocalDataResponse(TypedDict, Generic[T]):
    data: T
    meta: LocalDataMeta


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


class SuccessionLink(TypedDict):
    """The establishment that preceded or followed a head office."""

    siret: str
    date: str | None
    transfert_siege: bool | None
    continuite_economique: bool | None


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
    predecesseurs: NotRequired[list[SuccessionLink]]
    successeurs: NotRequired[list[SuccessionLink]]
    adresse_ligne_1: NotRequired[str | None]
    adresse_ligne_2: NotRequired[str | None]
    code_postal: NotRequired[str | None]
    ville: NotRequired[str | None]
    code_commune: NotRequired[str | None]
    departement: NotRequired[str | None]
    pays: NotRequired[str | None]


class CompanyEstablishments(TypedDict):
    """One page of the establishments of a company."""

    siren: str
    total: int  # every establishment, on all pages
    etablissements: list[Establishment]


class EstablishmentsMeta(ResponseMeta):
    source: Required[Literal["sirene_local"]]
    page: Required[int]
    per_page: Required[int]


class EstablishmentsResponse(TypedDict):
    data: CompanyEstablishments
    meta: EstablishmentsMeta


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
    modification_topics: NotRequired[list[str]]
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


class LiasseLine(TypedDict):
    """One line of a tax form. The meaning of `m1` to `m4` depends on the page and the code."""

    code: str
    m1: NotRequired[int]
    m2: NotRequired[int]
    m3: NotRequired[int]
    m4: NotRequired[int]


class AccountPage(TypedDict):
    numero: int
    liasses: list[LiasseLine]


class AnnualAccountFiling(TypedDict):
    """A confidential filing has no page, and none of the optional fields."""

    id: str
    date_cloture: str | None
    date_depot: str | None
    type_bilan: str | None
    confidentiality: str | None
    is_confidential: bool
    pages: list[AccountPage]
    num_chrono: NotRequired[str]
    code_greffe: NotRequired[str]
    code_devise: NotRequired[str]
    duree_exercice: NotRequired[int]  # in months
    updated_at: NotRequired[str]


class AnnualAccountsMeta(ResponseMeta):
    source: Required[Literal["inpi_rne_local", "unavailable"]]  # `unavailable`: an empty list proves nothing
    count: Required[int]


class AnnualAccountsResponse(TypedDict):
    data: list[AnnualAccountFiling]
    meta: AnnualAccountsMeta


class Association(TypedDict, total=False):
    """One association of the RNA register."""

    rna_id: Required[str]
    id_ex: str
    siret: str
    siren: str
    rup_mi: str
    date_creat: str
    date_decla: str
    date_publi: str
    date_disso: str
    nature: str
    groupement: str
    titre: str
    titre_court: str
    objet: str
    objet_social1: str
    objet_social2: str
    code_insee: str
    code_postal: str
    commune: str
    departement: str
    siteweb: str
    position: str  # `A` active, `D` dissolved
    maj_time: str


class AssociationsMeta(ResponseMeta):
    source: Required[Literal["rna_local", "unavailable"]]  # `unavailable`: an empty list proves nothing
    count: Required[int]  # rows of this page
    page: Required[int]
    per_page: Required[int]


class AssociationsResponse(TypedDict):
    data: list[Association]
    meta: AssociationsMeta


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


class IdccEntry(TypedDict):
    code: str
    label: NotRequired[str]


class CompanyEnrichment(TypedDict, total=False):
    """Open-data labels. A flag is False when the source lists the company without a current certification."""

    tva_verified: str
    lei: str
    lei_status: str
    idcc: list[IdccEntry]
    est_rge: bool
    est_qualiopi: bool
    est_bio: bool
    est_epv: bool
    egapro_score: int
    egapro_year: int


class CompanyProfile(TypedDict, total=False):
    siren: Required[str]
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
    nom_personne_physique: str | None
    prenom_usuel: str | None
    sexe: str | None
    domaine_activite: str | None
    naf_nomenclature: str | None
    forme_exercice: str | None
    annee_effectif: int | None
    date_cloture_exercice: str | None
    associe_unique: bool | None
    code_greffe: str | None
    statut_rne: str | None
    duree_personne_morale: int | None
    date_immatriculation_rne: str | None
    date_immatriculation_rcs: str | None
    date_debut_activite: str | None
    derniere_mise_a_jour_rne: str | None
    derniere_mise_a_jour_sirene: str | None
    qualite_artisan: bool | None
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
    activites_rne: list[str]
    formes_exercice: list[str]
    est_rge: bool  # absent, not None, when the source does not list the company
    est_organisme_formation: bool
    enrichment: CompanyEnrichment
    provenance: list[ProvenanceClaim]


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


class CourtDecisionSignals(TypedDict):
    total: int
    latest_decision_date: str | None


class DirectorSanctionHit(TypedDict):
    """A possible match with the DG Trésor asset freeze register, never a verdict: verify the identity."""

    registre_id: str
    normalized_name: str
    confidence: Literal["exact_name_and_birth_month", "name_homonym_warning"]
    nom: str
    prenom: str
    qualite: str | None
    source: Literal["dg_tresor"]
    verification_required: Literal[True]


class CompanySignals(TypedDict):
    siren: str
    health: HealthSignals
    financials: FinancialSignals
    governance: GovernanceSignals
    workforce: WorkforceSignals
    compliance: ComplianceSignals
    documents: DocumentSignals
    freshness: FreshnessInfo
    asset_freeze_hits: NotRequired[list[dict[str, Any]]]
    director_sanction_hits: NotRequired[list[DirectorSanctionHit]]
    court_decisions: NotRequired[CourtDecisionSignals]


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
    truncated: NotRequired[bool]  # only present, and true, when more answers exist than `total` counts
    decisions: list[CourtDecision]


CourtDecisionsSource = Literal["judilibre_local", "judilibre", "unsearched"]


class CourtDecisionsMeta(ResponseMeta):
    source: Required[CourtDecisionsSource]  # `unsearched`: no source was asked, an empty list proves nothing


class CourtDecisionsResponse(TypedDict):
    data: CourtDecisionsPage
    meta: CourtDecisionsMeta


WebhookEvent = Literal[
    "company.ceased",
    "company.collective_procedure",
    "company.business_sale",
    "company.accounts_deposited",
    "company.registry_changed",
    "company.notice_corrected",
    "company.notice_cancelled",
    "company.director_changed",
    "company.financials_filed",
    "company.document_filed",
    "company.capital_changed",
    "company.sanction_hit",
    "alert.matched",  # sent for a saved alert, whatever `event_types` the webhook lists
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
    "depot_comptes",
    "registry_changed",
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


class PappersRechercheParams(TypedDict, total=False):
    """List filters are comma-separated. A filter that is not listed here is refused with a 400."""

    q: str
    precision: Literal["standard", "exacte", "approximative"]
    page: int
    par_page: int
    curseur: str  # start with `*`, then pass the previous `curseurSuivant`
    par_curseur: int
    code_naf: str
    code_postal: str
    departement: str
    region: str  # INSEE region codes
    code_commune: str
    categorie_juridique: str
    tranche_effectif: str  # INSEE workforce codes, such as `11,12`
    tranche_effectif_min: str
    tranche_effectif_max: str
    date_creation_min: str  # a first of January, such as `01-01-2020`
    date_creation_max: str  # a 31 December, such as `31-12-2024`
    entreprise_cessee: PappersBoolean
    entreprise_employeuse: PappersBoolean
    economie_sociale_solidaire: PappersBoolean
    societe_a_mission: PappersBoolean


class PappersEntreprise(TypedDict, total=False):
    siren: Required[str]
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
    id_association: Required[str]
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


class DatasetSection(TypedDict, Generic[T]):
    """`total` counts every row, `items` holds the requested page."""

    total: int
    items: list[T]


class PropertyParcel(TypedDict, total=False):
    """One land parcel owned by the company (DGFiP)."""

    code_departement: str
    code_commune: str
    idu: str
    section: str
    numero: str
    denomination: str
    groupe_personne: str
    forme_juridique: str


class PropertyPremises(TypedDict, total=False):
    """One built premises owned by the company (DGFiP)."""

    code_departement: str
    code_commune: str
    adresse: str
    denomination: str
    nature_local: str
    groupe_personne: str


class ContractParty(TypedDict, total=False):
    """The other party. `siren` is absent for a foreign one, `siret` is None when it may not be shown."""

    siren: str
    siret: str | None
    nom: str


class PublicContract(TypedDict, total=False):
    """`acheteur` is set on contracts won, `titulaire` on contracts awarded."""

    id: str
    objet: str
    nature: str
    type: str
    procedure: str
    code_cpv: str
    montant: float
    duree_mois: float
    offres_recues: float
    date_notification: str
    date_publication: str
    siret: Required[str | None]
    acheteur: ContractParty | None
    titulaire: ContractParty | None


class HistoryPeriod(TypedDict, total=False):
    """SIRENE values between two dates. `date_fin` is absent for the current period."""

    date_debut: str
    date_fin: str
    etat_administratif: str
    denomination: str
    denomination_usuelle_1: str
    denomination_usuelle_2: str
    denomination_usuelle_3: str
    categorie_juridique: str
    code_naf: str
    naf_nomenclature: str
    nic_siege: str
    economie_sociale_solidaire: bool
    societe_mission: bool
    employeur: bool


class LinkedEstablishment(TypedDict, total=False):
    siren: str
    siret: str | None


class EstablishmentSuccession(TypedDict, total=False):
    """`siret` is the company's own establishment, `etablissement` the other one: each is None when hidden."""

    date_lien: str
    transfert_siege: bool
    continuite_economique: bool
    siret: Required[str | None]
    etablissement: Required[LinkedEstablishment | None]


class GroupEntity(TypedDict):
    """One entity consolidated with the company (GLEIF)."""

    lei: str
    siren: str | None
    denomination: str | None
    pays: str | None
    depuis: str | None


class GroupException(TypedDict):
    """Why a parent is not reported, as a GLEIF code."""

    parent: str
    motif: str


class AnnuaireFlags(TypedDict, total=False):
    """Only the flags that are true are present."""

    est_siae: bool
    type_siae: str
    est_avocat: bool
    a_aide_ademe: bool
    est_achats_responsables: bool
    est_alim_confiance: bool
    est_association: bool
    est_entrepreneur_spectacle: bool
    est_ess: bool
    est_administration: bool
    est_societe_mission: bool
    liste_finess_juridique: list[str]
    liste_idcc: list[str]


class HealthFacility(TypedDict, total=False):
    """A facility that may not be shown is left out of the list."""

    finess: str
    siren: str
    siret: str
    nom: str
    date_ouverture: str
    date_fermeture: str


class HealthEntity(TypedDict, total=False):
    """One FINESS legal entity and its facilities."""

    finess_juridique: Required[str]
    nom: str
    date_creation: str
    date_fermeture: str
    etablissements: Required[list[HealthFacility]]


class LobbyingRegistration(TypedDict, total=False):
    """HATVP register of interest representatives."""

    denomination: str
    categorie: str
    secteurs: list[str]
    niveaux_intervention: list[str]
    site_web: str
    date_premiere_publication: str


class DpoOrganisation(TypedDict, total=False):
    siren: str
    siret: str | None
    nom: str


class DpoDesignation(TypedDict, total=False):
    """Data protection officer declared to the CNIL. Persons are never named."""

    type_dpo: str
    date_designation: str
    organisme_designe: DpoOrganisation | None


class AdministrativeDecision(TypedDict, total=False):
    """One JADE decision, matched by company name: check for namesakes."""

    id: Required[str]
    titre: str
    date: str
    juridiction: str
    numero: str
    solution: str
    formation: str
    type_recours: str
    ecli: str
    correspondance: Required[Literal["nom"]]


class BlacklistEntry(TypedDict, total=False):
    """One entry of the AMF and ACPR blacklist, matched by company name: check for namesakes.

    `usurpation`: the entry impersonates a legitimate company, which is then the victim.
    """

    nom: Required[str]
    categorie: str
    date_inscription: str
    usurpation: Required[bool]
    correspondance: Required[Literal["nom"]]


class CollectiveAgreement(TypedDict, total=False):
    """One KALI agreement."""

    id: str
    idcc: Required[str]
    titre: str
    etat: str
    date_publication: str


class TitleHolder(TypedDict):
    siren: str
    nom: str | None


class IntellectualProperty(TypedDict, total=False):
    """One INPI trademark, patent or design notice."""

    numero: Required[str]
    titre: str
    type: str
    date_depot: str
    date_publication: str
    date_enregistrement: str
    date_expiration: str
    annee_publication: str
    annee_delivrance: str
    statut: str
    classes: list[str]
    deposants: Required[list[TitleHolder]]


class CompanyProperties(TypedDict):
    parcelles: DatasetSection[PropertyParcel]
    locaux: DatasetSection[PropertyPremises]


class CompanyContracts(TypedDict):
    titulaire: DatasetSection[PublicContract]
    acheteur: DatasetSection[PublicContract]


class HistorySeat(TypedDict):
    siret: str
    predecesseurs: list[EstablishmentSuccession]
    successeurs: list[EstablishmentSuccession]


class CompanyHistory(TypedDict):
    periodes: DatasetSection[HistoryPeriod]
    predecesseurs: DatasetSection[EstablishmentSuccession]
    successeurs: DatasetSection[EstablishmentSuccession]
    siege: NotRequired[HistorySeat]


class CompanyGroup(TypedDict):
    lei: str | None
    parent_direct: GroupEntity | None
    parent_ultime: GroupEntity | None
    exceptions: list[GroupException]
    filiales_directes: DatasetSection[GroupEntity]
    filiales_ultimes: DatasetSection[GroupEntity]


class CompanyCompliance(TypedDict):
    annuaire: DatasetSection[AnnuaireFlags]
    finess: DatasetSection[HealthEntity]
    hatvp: DatasetSection[LobbyingRegistration]
    cnil_dpo: DatasetSection[DpoDesignation]
    jade: DatasetSection[AdministrativeDecision]
    amf_acpr_blacklist: NotRequired[DatasetSection[BlacklistEntry]]
    conventions_collectives: list[CollectiveAgreement]


Coverage = Literal["loaded", "partial", "unavailable"]
"""`loaded`: all the titles known to INPI, possibly none; `partial`: some may be missing."""


class TitleCoverage(TypedDict):
    marques: Coverage
    brevets: Coverage
    dessins: Coverage


class TitleDates(TypedDict):
    """When each kind was last read from its source."""

    marques: str | None
    brevets: str | None
    dessins: str | None


class CompanyIp(TypedDict):
    marques: DatasetSection[IntellectualProperty]
    brevets: DatasetSection[IntellectualProperty]
    dessins: DatasetSection[IntellectualProperty]
    coverage: NotRequired[TitleCoverage]
    as_of: NotRequired[TitleDates]
