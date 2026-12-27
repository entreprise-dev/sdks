type Nullable<T> = { [K in keyof T]?: T[K] | null };

export interface ResponseMeta {
  request_id?: string;
  /** Version of the corpus that answered. */
  generation_id?: string | null;
  latency_ms?: number;
  /** True when a live source missed its time budget. */
  partial?: boolean;
  provenance?: ProvenanceClaim[];
  /** On paginated lists: every item that matches the filters. */
  total?: number;
  /** On paginated lists: true when more items follow this page. */
  truncated?: boolean;
  /** Pass it back as `cursor` to read the next page. */
  next_cursor?: string | null;
  [field: string]: unknown;
}

/** Which official source a section of the response came from. */
export interface ProvenanceClaim {
  section: string;
  source: string;
  source_url: string | null;
  collected_at: string;
}

export interface ApiResponse<T> {
  data: T;
  meta: ResponseMeta;
}

/** Which local register answered. `unavailable`: it is not loaded, so an empty list proves nothing. */
export type LocalDataSource =
  | "dgfip_local"
  | "decp_local"
  | "sirene_history_local"
  | "gleif_local"
  | "compliance_local"
  | "inpi_pi_local"
  | "unavailable";

/** `meta` of the six local datasets, from `getProperties` to `getIp`. */
export interface LocalDataMeta extends ResponseMeta {
  source: LocalDataSource;
  page: number;
  per_page: number;
}

export interface LocalDataResponse<T> {
  data: T;
  meta: LocalDataMeta;
}

export interface GetCompanyOptions {
  /** Enrich from official live sources within a bounded time budget. */
  live?: boolean;
}

export interface CompanySignalsOptions {
  /**
   * `true` asks the official registers first, `false` guarantees that no register is called.
   * By default, local copies answer and a register is only asked for what they lack, or when the RNE copy is over 7 days old.
   */
  live?: boolean;
}

export interface BodaccListOptions {
  /** Default 100, maximum 500. */
  limit?: number;
  /** Opaque `meta.next_cursor` of the previous page. */
  cursor?: string;
  /** `collective`, `dpc`, `creation`, `modification`, `vente`, `radiation`... */
  famille?: string;
  /** Earliest publication date, `YYYY-MM-DD`. */
  date_min?: string;
  /** Latest publication date, `YYYY-MM-DD`. */
  date_max?: string;
}

export interface DatasetPageOptions {
  /** From 1. */
  page?: number;
  /** Default 20, maximum 100. */
  per_page?: number;
}

export interface CourtDecisionsOptions {
  /** Zero-based. */
  page?: number;
  /** Default 10, maximum 50. */
  page_size?: number;
}

export interface ProspectionFilters {
  q?: string;
  search_mode?: "exact" | "prefix" | "typo" | "auto";
  naf?: readonly string[];
  naf25?: readonly string[];
  departments?: readonly string[];
  postal_codes?: readonly string[];
  communes?: readonly string[];
  employee_bands?: readonly string[];
  legal_categories?: readonly string[];
  /** `A` active, `C` closed. */
  status?: "A" | "C";
  legal_entities_only?: boolean;
  creation_year_min?: number;
  creation_year_max?: number;
  ess?: boolean;
  mission?: boolean;
  employer?: boolean;
  hq_employer?: boolean;
}

export interface ExportParams extends ProspectionFilters {
  /** 1 to 100 000, the default. */
  max_rows?: number;
}

export interface SearchParams extends ProspectionFilters {
  page?: number;
  /** Maximum 100. */
  per_page?: number;
  /** The previous `next_cursor`, with the same filters. */
  cursor?: string;
  facets?: boolean;
  include_cards?: boolean;
}

export interface FacetBucket {
  value: string;
  count: number;
}

export type FacetName =
  | "naf"
  | "naf25"
  | "departments"
  | "employee_bands"
  | "legal_categories"
  | "status"
  | "creation_years";

export interface SearchResponse {
  total: number;
  page: number;
  per_page: number;
  next_cursor: string | null;
  sirens: string[];
  /** Absent when `include_cards` is false. */
  cards?: CompanyCard[];
  /** Present when `facets` is true. */
  facets?: Record<FacetName, FacetBucket[]>;
}

export interface CompanyCard {
  siren: string;
  denomination: string;
  sigle: string;
  enseigne: string[];
  nom: string;
  state: string;
  revision: string;
  activity: string;
  naf2: string;
  naf25: string;
  category: string;
  legal: boolean;
  band: string;
  hq_employer: string;
  employer: string;
  ess: string;
  mission: string;
  year?: number | null;
  dept: string;
  postal: string;
  commune: string;
  /** Absent when publicly diffusible. */
  diffusion?: string;
  nic_siege?: string;
  date_creation?: string;
  adresse_siege?: string;
  annee_effectif?: number;
  prenom_usuel?: string;
}

/** An active legal entity without a known opt-out, with the evidence to keep on file. */
export interface OutreachCompany {
  siren: string;
  company_name: string;
  legal_category: string;
  naf_code: string | null;
  naf_label: string | null;
  department: string | null;
  postal_code: string | null;
  commune: string | null;
  employee_band: string | null;
  creation_date: string | null;
  jurisdiction: string;
  subscriber_type: string;
  subscriber_evidence: string;
  source_url: string;
}

/** The establishment that preceded or followed a head office. */
export interface SuccessionLink {
  siret: string;
  date: string | null;
  transfert_siege: boolean | null;
  continuite_economique: boolean | null;
}

export interface Establishment {
  siret: string;
  siege: boolean;
  etat_administratif?: string | null;
  date_creation?: string | null;
  date_fermeture?: string | null;
  nom_commercial?: string | null;
  code_naf?: string | null;
  libelle_code_naf?: string | null;
  naf_nomenclature?: string | null;
  code_naf_2025?: string | null;
  tranche_effectif?: string | null;
  annee_effectif?: number | null;
  etablissement_employeur?: boolean | null;
  predecesseurs?: SuccessionLink[];
  successeurs?: SuccessionLink[];
  adresse_ligne_1?: string | null;
  adresse_ligne_2?: string | null;
  code_postal?: string | null;
  ville?: string | null;
  code_commune?: string | null;
  departement?: string | null;
  pays?: string | null;
}

/** One page of the establishments of a company. */
export interface CompanyEstablishments {
  siren: string;
  /** Every establishment, on all pages. */
  total: number;
  etablissements: Establishment[];
}

export interface EstablishmentsMeta extends ResponseMeta {
  source: "sirene_local";
  page: number;
  per_page: number;
}

export interface EstablishmentsResponse {
  data: CompanyEstablishments;
  meta: EstablishmentsMeta;
}

export interface Director {
  personne_morale: boolean;
  qualite?: string | null;
  nom?: string | null;
  prenom?: string | null;
  prenom_usuel?: string | null;
  nom_complet?: string | null;
  siren?: string | null;
  denomination?: string | null;
  date_prise_de_poste?: string | null;
}

export interface FinancialAccount {
  annee: number;
  date_cloture_exercice?: string | null;
  date_depot?: string | null;
  duree_exercice?: number | null;
  type_comptes?: string | null;
  confidentialite?: boolean | null;
  confidentialite_compte_de_resultat?: boolean | null;
  chiffre_affaires?: number | null;
  resultat?: number | null;
  effectif?: number | null;
  /** Financial ratios are extra top-level keys. */
  [ratio: string]: string | number | boolean | null | undefined;
}

/** Annual accounts filing. */
export interface BodaccDepot {
  /** Fiscal year end, `YYYY-MM-DD`. */
  date_cloture?: string;
  type_depot?: string;
  descriptif?: string;
  confidentiel?: boolean;
}

/** Seller or buyer of a business. */
export interface BodaccParty {
  denomination?: string;
  siren?: string;
}

/** Sale or transfer of a business. */
export interface BodaccVente {
  categorie?: string;
  origine_fonds?: string;
  prix_euros?: number;
  devise?: string;
  date_acte?: string;
  publicite_legale?: string;
  opposition?: string;
  vendeurs?: BodaccParty[];
  acquereurs?: BodaccParty[];
}

/** Earlier notice that this one corrects or cancels. */
export interface BodaccRef {
  publication?: string;
  numero_parution?: string;
  date_parution?: string;
  numero_annonce?: string;
}

export interface BodaccNotice {
  id: string;
  numero_parution?: string | null;
  numero_annonce?: string | null;
  date_parution?: string | null;
  famille?: string | null;
  type_avis?: string | null;
  tribunal?: string | null;
  nature_jugement?: string | null;
  date_jugement?: string | null;
  contenu?: string | null;
  url?: string | null;
  famille_jugement?: string;
  type_jugement?: string;
  depot?: BodaccDepot;
  vente?: BodaccVente;
  modification?: string;
  modification_topics?: string[];
  date_cessation_activite?: string;
  date_debut_activite?: string;
  avis_precedent?: BodaccRef;
  /** Id of the later notice that cancels this one. */
  annule_par?: string;
}

/** One line of a tax form. The meaning of `m1` to `m4` depends on the page and the code. */
export interface LiasseLine {
  code: string;
  m1?: number;
  m2?: number;
  m3?: number;
  m4?: number;
}

export interface AccountPage {
  numero: number;
  liasses: LiasseLine[];
}

/** A confidential filing has no page, and none of the optional fields. */
export interface AnnualAccountFiling {
  id: string;
  date_cloture: string | null;
  date_depot: string | null;
  type_bilan: string | null;
  confidentiality: string | null;
  is_confidential: boolean;
  pages: AccountPage[];
  num_chrono?: string;
  code_greffe?: string;
  code_devise?: string;
  /** In months. */
  duree_exercice?: number;
  updated_at?: string;
}

/** `unavailable`: the register is not loaded, so an empty list proves nothing. */
export interface AnnualAccountsMeta extends ResponseMeta {
  source: "inpi_rne_local" | "unavailable";
  count: number;
}

export interface AnnualAccountsResponse {
  data: AnnualAccountFiling[];
  meta: AnnualAccountsMeta;
}

/** One association of the RNA register. */
export interface Association {
  rna_id: string;
  id_ex?: string;
  siret?: string;
  siren?: string;
  rup_mi?: string;
  date_creat?: string;
  date_decla?: string;
  date_publi?: string;
  date_disso?: string;
  nature?: string;
  groupement?: string;
  titre?: string;
  titre_court?: string;
  objet?: string;
  objet_social1?: string;
  objet_social2?: string;
  code_insee?: string;
  code_postal?: string;
  commune?: string;
  departement?: string;
  siteweb?: string;
  /** `A` active, `D` dissolved. */
  position?: string;
  maj_time?: string;
}

export interface AssociationSearchParams {
  /** Name or purpose, 200 characters at most. */
  q: string;
  departement?: string;
  /** Default true. */
  active_only?: boolean;
  /** From 1 to 100. */
  page?: number;
  /** Default 20, maximum 100. */
  per_page?: number;
}

/** `unavailable`: the register is not loaded, so an empty list proves nothing. */
export interface AssociationsMeta extends ResponseMeta {
  source: "rna_local" | "unavailable";
  /** Rows of this page. */
  count: number;
  page: number;
  per_page: number;
}

export interface AssociationsResponse {
  data: Association[];
  meta: AssociationsMeta;
}

/** Collective agreement. */
export interface ConventionCollective {
  idcc: string;
  nom: string | null;
}

export interface CompanyDocument {
  id: string;
  kind: "statuts" | "acte" | "comptes_annuels" | "avis_sirene" | "fiche_synthese" | "other";
  type_document: string;
  nom: string | null;
  date_document: string | null;
  date_depot: string | null;
  confidentiality: { state: "public" | "public_balance_sheet_only" | "restricted" | "unknown"; code?: number };
  deleted: boolean;
  source_updated_at: string | null;
  verified_at: string | null;
}

export interface DownloadableDocument extends CompanyDocument {
  /** Null when the PDF is not public. */
  download_token: string | null;
}

export interface IdccEntry {
  code: string;
  label?: string;
}

/** Open-data labels and identifiers. A flag is false when the source lists the company without a current certification. */
export interface CompanyEnrichment {
  tva_verified?: string;
  lei?: string;
  lei_status?: string;
  idcc?: IdccEntry[];
  est_rge?: boolean;
  est_qualiopi?: boolean;
  est_bio?: boolean;
  est_epv?: boolean;
  egapro_score?: number;
  egapro_year?: number;
}

export type CompanyProfile = { siren: string; [field: string]: unknown } & Nullable<{
  denomination: string;
  sigle: string;
  categorie_juridique: string;
  forme_juridique: string;
  etat_administratif: string;
  date_creation: string;
  date_cessation: string;
  /** `P`: partially diffusible, the identity is redacted. */
  diffusion_status: string;
  code_naf: string;
  libelle_code_naf: string;
  code_naf_2025: string;
  objet_social: string;
  tranche_effectif: string;
  effectif: string;
  effectif_min: number;
  effectif_max: number;
  entreprise_employeuse: boolean;
  economie_sociale_solidaire: boolean;
  societe_a_mission: boolean;
  capital: number;
  devise_capital: string;
  greffe: string;
  numero_rcs: string;
  statut_rcs: string;
  numero_tva_intracommunautaire: string;
  siege: Establishment;
  nom_personne_physique: string;
  prenom_usuel: string;
  sexe: string;
  domaine_activite: string;
  naf_nomenclature: string;
  forme_exercice: string;
  annee_effectif: number;
  date_cloture_exercice: string;
  associe_unique: boolean;
  code_greffe: string;
  statut_rne: string;
  duree_personne_morale: number;
  date_immatriculation_rne: string;
  date_immatriculation_rcs: string;
  date_debut_activite: string;
  derniere_mise_a_jour_rne: string;
  derniere_mise_a_jour_sirene: string;
  qualite_artisan: boolean;
}> &
  Partial<{
    etablissements: Establishment[];
    etablissements_count: number;
    etablissements_truncated: boolean;
    dirigeants: Director[];
    finances: FinancialAccount[];
    procedures_collectives: BodaccNotice[];
    conventions_collectives: ConventionCollective[];
    documents: CompanyDocument[];
    source_freshness: FreshnessInfo;
    activites_rne: string[];
    formes_exercice: string[];
    /** Absent, not null, when the source does not list the company. */
    est_rge: boolean;
    est_organisme_formation: boolean;
    enrichment: CompanyEnrichment;
    provenance: ProvenanceClaim[];
  }>;

export interface HealthSignals {
  status: "active" | "distressed" | "ceased" | "unknown";
  age_years: number | null;
  has_collective_procedure: boolean;
  collective_procedures_count: number;
  latest_collective_date: string | null;
  latest_collective_nature: string | null;
  bodacc_notices_count: number;
}

/** Figures are null when the accounts are confidential. */
export interface FinancialSignals {
  latest_fiscal_year: number | null;
  public_years_count: number;
  confidential_years_count: number;
  revenue_eur: number | null;
  net_income_eur: number | null;
  revenue_growth_yoy_pct: number | null;
  net_margin_pct: number | null;
  is_profitable: boolean | null;
  accounts_confidential: boolean;
}

export interface GovernanceSignals {
  is_legal_entity: boolean | null;
  directors_count: number;
  has_recent_director_change_12m: boolean;
  latest_director_appointment: string | null;
  capital_eur: number | null;
}

export interface WorkforceSignals {
  is_employer: boolean | null;
  employee_band: string | null;
  employees_min: number | null;
  employees_max: number | null;
  establishments_count: number;
}

export interface ComplianceSignals {
  is_diffusible: boolean;
  commercial_opt_out: boolean | null;
  tva_number: string | null;
  is_ess: boolean | null;
  is_societe_a_mission: boolean | null;
  conventions_collectives_count: number;
}

export interface DocumentSignals {
  total_public_documents: number;
  has_statuts: boolean;
  has_annual_accounts: boolean;
  latest_filing_date: string | null;
}

export interface FreshnessInfo {
  corpus_generation: string | null;
  corpus_date: string | null;
  enriched_at: string | null;
  stale: boolean;
  partial: boolean;
}

/** A possible match with the DG Trésor asset freeze register, never a verdict: verify the identity. */
export interface DirectorSanctionHit {
  registre_id: string;
  normalized_name: string;
  confidence: "exact_name_and_birth_month" | "name_homonym_warning";
  nom: string;
  prenom: string;
  qualite: string | null;
  source: "dg_tresor";
  verification_required: true;
}

export interface CompanySignals {
  siren: string;
  health: HealthSignals;
  financials: FinancialSignals;
  governance: GovernanceSignals;
  workforce: WorkforceSignals;
  compliance: ComplianceSignals;
  documents: DocumentSignals;
  freshness: FreshnessInfo;
  asset_freeze_hits?: Array<Record<string, unknown>>;
  director_sanction_hits?: DirectorSanctionHit[];
  court_decisions?: { total: number; latest_decision_date: string | null };
}

export interface CourtDecision {
  id: string;
  jurisdiction: string | null;
  chamber: string | null;
  number: string | null;
  ecli: string | null;
  decision_date: string | null;
  solution: string | null;
  publication: string[];
  summary: string | null;
  themes: string[];
  url: string;
}

export interface CourtDecisionsPage {
  total: number;
  page: number;
  page_size: number;
  query_used: string;
  /** Only present, and true, when Judilibre had more answers than were read: `total` only counts these. */
  truncated?: boolean;
  decisions: CourtDecision[];
}

/** `unsearched`: no source could be asked, so an empty list proves nothing. */
export type CourtDecisionsSource = "judilibre_local" | "judilibre" | "unsearched";

export interface CourtDecisionsMeta extends ResponseMeta {
  source: CourtDecisionsSource;
}

export interface CourtDecisionsResponse {
  data: CourtDecisionsPage;
  meta: CourtDecisionsMeta;
}

export type WebhookEvent =
  | "company.ceased"
  | "company.collective_procedure"
  | "company.business_sale"
  | "company.accounts_deposited"
  | "company.registry_changed"
  | "company.notice_corrected"
  | "company.notice_cancelled"
  | "company.director_changed"
  | "company.financials_filed"
  | "company.document_filed"
  | "company.capital_changed"
  | "company.sanction_hit"
  /** Sent for a saved alert, whatever `event_types` the webhook lists. */
  | "alert.matched";

export interface CreateWebhookParams {
  /** Public `https://` address. */
  url: string;
  /** Defaults to `*`, every event. */
  event_types?: readonly (WebhookEvent | "*")[];
}

export interface Webhook {
  id: string;
  url: string;
  event_types: string[];
  active: boolean;
  created_at: string;
}

export interface CreatedWebhook extends Webhook {
  signing_secret: string;
}

export interface WatchTarget {
  /** Defaults to the first active webhook, unless `email_to` is given. */
  webhook_id?: string;
  /** Notify this address, instead of or on top of a webhook. */
  email_to?: string;
}

export interface CreateWatchParams extends WatchTarget {
  siren: string;
}

export interface BulkWatchParams extends WatchTarget {
  /** 1 to 100 SIRENs. */
  sirens: readonly string[];
}

export interface BulkWatchResult {
  added: string[];
  /** Already watched this way, or absent from the registry. */
  skipped: string[];
  invalid: string[];
}

export interface Watch {
  siren: string;
  denomination: string | null;
  webhook_id: string | null;
  email_to: string | null;
  created_at: string;
}

export type AlertEventType =
  | "creation"
  | "procedure_collective"
  | "cession_fonds"
  | "director_changed"
  | "status_changed"
  | "capital_changed"
  | "depot_comptes"
  | "registry_changed";

export type AlertFrequency = "realtime" | "daily";

/** Filters are cumulative: set at least one, or `wildcard`. */
export type CreateAlertParams = {
  name: string;
  event_types: readonly AlertEventType[];
  /** Divisions, groups, classes or subclasses, such as `56` or `56.10A`. */
  naf_prefixes?: readonly string[];
  departements?: readonly string[];
  capital_min_euros?: number;
  /** Required to follow every company, without any filter. */
  wildcard?: boolean;
  /** Defaults to `realtime` for a webhook, `daily` for an email. */
  frequency?: AlertFrequency;
} & (
  | { channel_type: "webhook"; webhook_id: string; email_to?: never }
  | { channel_type: "email"; email_to: string; webhook_id?: never }
);

export type SavedAlert = {
  id: string;
  name: string;
  event_types: AlertEventType[];
  naf_prefixes: string[];
  departements: string[];
  capital_min_euros: number | null;
  frequency: AlertFrequency;
  active: boolean;
  created_at: string;
  last_matched_at: string | null;
} & ({ channel_type: "webhook"; webhook_id: string } | { channel_type: "email"; email_to: string });

/** One company that matched an alert. */
export interface AlertDelivery {
  id: number;
  siren: string;
  event_type: AlertEventType;
  channel_type: "webhook" | "email";
  status: string;
  attempts: number;
  last_error: string | null;
  payload: Record<string, unknown>;
  created_at: string;
  delivered_at: string | null;
}

export interface Deleted {
  deleted: true;
}

export interface UsageCounter {
  used: number;
  limit: number;
}

export interface AccountUsage {
  email: string;
  plan: "free" | "starter" | "pro" | "scale";
  /** First day of the next month, when the counters restart. */
  period_end: string;
  calls: UsageCounter;
  /** Exported rows. */
  exports: UsageCounter;
}

export type PappersEntrepriseParams = ({ siren: string; siret?: string } | { siren?: string; siret: string }) & {
  /** Entreprise.dev only: 1 to 1,000 notices, 100 by default. */
  bodacc_limit?: number;
  /** Comma-separated fields, such as `representants_legaux,labels`. */
  champs_supplementaires?: string;
  format_publications_bodacc?: "objet" | "texte";
  publications_bodacc_brutes?: boolean;
  validite_tva_intracommunautaire?: boolean;
  [param: string]: PappersParam;
};

type PappersParam = string | number | boolean | undefined;

/** List filters are comma-separated. A filter that is not listed here is refused with a 400. */
export interface PappersRechercheParams {
  q?: string;
  /** Default `standard`. */
  precision?: "standard" | "exacte" | "approximative";
  page?: number;
  par_page?: number;
  /** Start with `*`, then pass the previous `curseurSuivant`. */
  curseur?: string;
  par_curseur?: number;
  code_naf?: string;
  code_postal?: string;
  departement?: string;
  /** Comma-separated INSEE region codes. */
  region?: string;
  code_commune?: string;
  categorie_juridique?: string;
  /** INSEE workforce codes, such as `11,12`. */
  tranche_effectif?: string;
  tranche_effectif_min?: string;
  tranche_effectif_max?: string;
  /** A first of January, such as `01-01-2020`. */
  date_creation_min?: string;
  /** A 31 December, such as `31-12-2024`. */
  date_creation_max?: string;
  entreprise_cessee?: PappersBoolean;
  entreprise_employeuse?: PappersBoolean;
  economie_sociale_solidaire?: PappersBoolean;
  societe_a_mission?: PappersBoolean;
  [param: string]: PappersParam;
}

export interface PappersSuggestionsParams {
  q: string;
  longueur?: number;
  /** Comma-separated targets. */
  cibles?: string;
}

/** Pappers mixes booleans and 0/1 across routes. */
export type PappersBoolean = boolean | 0 | 1;

type PappersIdentity = Nullable<{
  siren_formate: string;
  nom_entreprise: string;
  denomination: string;
  personne_morale: PappersBoolean;
  categorie_juridique: string;
  forme_juridique: string;
  code_naf: string;
  libelle_code_naf: string;
  date_creation: string;
  entreprise_cessee: PappersBoolean;
  entreprise_employeuse: PappersBoolean;
  tranche_effectif: string;
  siege: PappersEtablissement;
}>;

export type PappersEtablissement = { siret: string; [field: string]: unknown };

export type PappersResultat = { siren: string; [field: string]: unknown } & PappersIdentity;

export type PappersEntreprise = PappersResultat &
  Nullable<{
    capital: number;
    numero_tva_intracommunautaire: string;
    /** The requested establishment, on a `siret` lookup. */
    etablissement: PappersEtablissement;
    etablissements: PappersEtablissement[];
    representants: Record<string, unknown>[];
    finances: Record<string, unknown>[];
    publications_bodacc: Record<string, unknown>[];
    procedures_collectives: Record<string, unknown>[];
  }>;

export interface PappersRecherche {
  resultats: PappersResultat[];
  total?: number;
  page?: number;
  curseurSuivant?: string;
}

export type PappersSuggestions = {
  [group in `resultats_${string}`]?: PappersResultat[];
};

export interface PappersSuiviJetons {
  jetons_abonnement: number;
  jetons_abonnement_utilises: number;
  jetons_pay_as_you_go_restants: number;
  jetons_utilises: number;
  jetons_restants: number;
}

/** Either `siren`, or at least one of the names. */
export interface PappersRechercheDirigeantsParams {
  siren?: string;
  q?: string;
  nom_dirigeant?: string;
  prenom_dirigeant?: string;
  page?: number;
  par_page?: number;
}

export type PappersDirigeant = { [field: string]: unknown } & Nullable<{
  personne_morale: PappersBoolean;
  qualite: string;
  qualites: string[];
  nom: string;
  prenom: string;
  nom_complet: string;
  /** `YYYY-MM`: the exact birth date is never served. */
  date_de_naissance_rgpd: string;
  nationalite: string;
  /** Legal entities only, like `denomination`. */
  siren: string;
  denomination: string;
  nb_entreprises_total: number;
  entreprises: PappersResultat[];
}>;

export interface PappersRecherchePublicationsParams {
  q?: string;
  siren?: string;
  type_publication?: string;
  /** `YYYY-MM-DD`, like `date_publication_max`. */
  date_publication_min?: string;
  date_publication_max?: string;
  page?: number;
  par_page?: number;
}

/** @deprecated `PappersPublication.entreprise` replaces the list of these. */
export interface PappersPublicationCompany {
  siren: string;
  nom_entreprise?: string | null;
}

export interface PappersPublication {
  siren: string;
  type: string | null;
  date: string | null;
  contenu: string;
  entreprise: PappersResultat;
}

/** Without `annee`, every known fiscal year. */
export interface PappersComptesParams {
  siren: string;
  /** Comma-separated years. */
  annee?: string | number;
}

export type PappersCompteAnnuel = { [field: string]: unknown } & Nullable<{
  date_depot: string;
  date_cloture: string;
  type_comptes: string;
  libelle_type_comptes: string;
  /** `true` on a confidential filing, whose figures are withheld; else `null`. */
  confidentialite: boolean;
}> & {
  sections: { libelle: string; liasses: PappersLiasse[] }[];
  ratios: Record<string, number | null>;
};

export interface PappersLiasse {
  code: string;
  libelle: string | null;
  colonnes: { libelle: string; valeur: number | null }[];
}

/** The filings of each fiscal year. */
export type PappersComptes = Record<string, PappersCompteAnnuel[]>;

export interface PappersRechercheDocumentsParams {
  siren: string;
  date_depot_document_min?: string;
  date_depot_document_max?: string;
  page?: number;
  par_page?: number;
}

export interface PappersDocument {
  type: "acte" | "comptes";
  /** `null` when the filing cannot be downloaded. */
  token: string | null;
  date_depot: string | null;
  titres: { type: string | null; decision: string | null }[];
  mentions: unknown[];
  entreprise: PappersResultat;
}

export type PappersAssociationParams = { id_association: string } | { siren: string } | { siret: string };

export type PappersAssociation = { id_association: string; [field: string]: unknown } & Nullable<{
  denomination: string;
  siren: string;
  siret: string;
  objet: string;
  date_creation: string;
  position_activite: string;
}>;

export interface PappersPage<T> {
  resultats: T[];
  total: number;
  page: number;
}

/** `total` counts every row, `items` holds the requested page. */
export interface DatasetSection<T> {
  total: number;
  items: T[];
}

/** One land parcel owned by the company (DGFiP). */
export interface PropertyParcel {
  code_departement?: string;
  code_commune?: string;
  idu?: string;
  section?: string;
  numero?: string;
  denomination?: string;
  groupe_personne?: string;
  forme_juridique?: string;
}

/** One built premises owned by the company (DGFiP). */
export interface PropertyPremises {
  code_departement?: string;
  code_commune?: string;
  adresse?: string;
  denomination?: string;
  nature_local?: string;
  groupe_personne?: string;
}

/** The other party. `siren` is absent for a foreign one, `siret` is null when it may not be shown. */
export interface ContractParty {
  siren?: string;
  siret?: string | null;
  nom?: string;
}

/** `acheteur` is set on contracts won, `titulaire` on contracts awarded. */
export interface PublicContract {
  id?: string;
  objet?: string;
  nature?: string;
  type?: string;
  procedure?: string;
  code_cpv?: string;
  montant?: number;
  duree_mois?: number;
  offres_recues?: number;
  date_notification?: string;
  date_publication?: string;
  siret: string | null;
  acheteur?: ContractParty | null;
  titulaire?: ContractParty | null;
}

/** SIRENE values between two dates. `date_fin` is absent for the current period. */
export interface HistoryPeriod {
  date_debut?: string;
  date_fin?: string;
  etat_administratif?: string;
  denomination?: string;
  denomination_usuelle_1?: string;
  denomination_usuelle_2?: string;
  denomination_usuelle_3?: string;
  categorie_juridique?: string;
  code_naf?: string;
  naf_nomenclature?: string;
  nic_siege?: string;
  economie_sociale_solidaire?: boolean;
  societe_mission?: boolean;
  employeur?: boolean;
}

export interface LinkedEstablishment {
  siren?: string;
  siret?: string | null;
}

/** `siret` is the company's own establishment, `etablissement` the other one: each is null when it may not be shown. */
export interface EstablishmentSuccession {
  date_lien?: string;
  transfert_siege?: boolean;
  continuite_economique?: boolean;
  siret: string | null;
  etablissement: LinkedEstablishment | null;
}

/** One entity consolidated with the company (GLEIF). */
export interface GroupEntity {
  lei: string;
  siren: string | null;
  denomination: string | null;
  pays: string | null;
  depuis: string | null;
}

/** Why a parent is not reported, as a GLEIF code. */
export interface GroupException {
  parent: string;
  motif: string;
}

/** Only the flags that are true are present. */
export interface AnnuaireFlags {
  est_siae?: boolean;
  type_siae?: string;
  est_avocat?: boolean;
  a_aide_ademe?: boolean;
  est_achats_responsables?: boolean;
  est_alim_confiance?: boolean;
  est_association?: boolean;
  est_entrepreneur_spectacle?: boolean;
  est_ess?: boolean;
  est_administration?: boolean;
  est_societe_mission?: boolean;
  liste_finess_juridique?: string[];
  liste_idcc?: string[];
}

/** A facility that may not be shown is left out of the list. */
export interface HealthFacility {
  finess?: string;
  siren?: string;
  siret?: string;
  nom?: string;
  date_ouverture?: string;
  date_fermeture?: string;
}

/** One FINESS legal entity and its facilities. */
export interface HealthEntity {
  finess_juridique: string;
  nom?: string;
  date_creation?: string;
  date_fermeture?: string;
  etablissements: HealthFacility[];
}

/** HATVP register of interest representatives. */
export interface LobbyingRegistration {
  denomination?: string;
  categorie?: string;
  secteurs?: string[];
  niveaux_intervention?: string[];
  site_web?: string;
  date_premiere_publication?: string;
}

export interface DpoOrganisation {
  siren?: string;
  siret?: string | null;
  nom?: string;
}

/** Data protection officer declared to the CNIL. Persons are never named. */
export interface DpoDesignation {
  type_dpo?: string;
  date_designation?: string;
  organisme_designe?: DpoOrganisation | null;
}

/** One JADE decision, matched by company name: check for namesakes. */
export interface AdministrativeDecision {
  id: string;
  titre?: string;
  date?: string;
  juridiction?: string;
  numero?: string;
  solution?: string;
  formation?: string;
  type_recours?: string;
  ecli?: string;
  correspondance: "nom";
}

/**
 * One entry of the AMF and ACPR blacklist, matched by company name: check for namesakes.
 * `usurpation`: the entry impersonates a legitimate company, which is then the victim.
 */
export interface BlacklistEntry {
  nom: string;
  categorie?: string;
  date_inscription?: string;
  usurpation: boolean;
  correspondance: "nom";
}

/** One KALI agreement. */
export interface CollectiveAgreement {
  id?: string;
  idcc: string;
  titre?: string;
  etat?: string;
  date_publication?: string;
}

export interface TitleHolder {
  siren: string;
  nom: string | null;
}

/** One INPI trademark, patent or design notice. */
export interface IntellectualProperty {
  numero: string;
  titre?: string;
  type?: string;
  date_depot?: string;
  date_publication?: string;
  date_enregistrement?: string;
  date_expiration?: string;
  /** Year alone, when the source states no day. */
  annee_publication?: string;
  annee_delivrance?: string;
  statut?: string;
  classes?: string[];
  deposants: TitleHolder[];
}

export interface CompanyProperties {
  parcelles: DatasetSection<PropertyParcel>;
  locaux: DatasetSection<PropertyPremises>;
}

export interface CompanyContracts {
  titulaire: DatasetSection<PublicContract>;
  acheteur: DatasetSection<PublicContract>;
}

export interface HistorySeat {
  siret: string;
  predecesseurs: EstablishmentSuccession[];
  successeurs: EstablishmentSuccession[];
}

export interface CompanyHistory {
  periodes: DatasetSection<HistoryPeriod>;
  predecesseurs: DatasetSection<EstablishmentSuccession>;
  successeurs: DatasetSection<EstablishmentSuccession>;
  siege?: HistorySeat;
}

export interface CompanyGroup {
  lei: string | null;
  parent_direct: GroupEntity | null;
  parent_ultime: GroupEntity | null;
  exceptions: GroupException[];
  filiales_directes: DatasetSection<GroupEntity>;
  filiales_ultimes: DatasetSection<GroupEntity>;
}

export interface CompanyCompliance {
  annuaire: DatasetSection<AnnuaireFlags>;
  finess: DatasetSection<HealthEntity>;
  hatvp: DatasetSection<LobbyingRegistration>;
  cnil_dpo: DatasetSection<DpoDesignation>;
  jade: DatasetSection<AdministrativeDecision>;
  amf_acpr_blacklist?: DatasetSection<BlacklistEntry>;
  conventions_collectives: CollectiveAgreement[];
}

/**
 * `loaded`: these are all the titles known to INPI, possibly none.
 * `partial`: some may be missing, because this company was not fully synced yet.
 */
export type Coverage = "loaded" | "partial" | "unavailable";

export interface TitleCoverage {
  marques: Coverage;
  brevets: Coverage;
  dessins: Coverage;
}

/** When each kind was last read from its source. */
export interface TitleDates {
  marques: string | null;
  brevets: string | null;
  dessins: string | null;
}

export interface CompanyIp {
  marques: DatasetSection<IntellectualProperty>;
  brevets: DatasetSection<IntellectualProperty>;
  dessins: DatasetSection<IntellectualProperty>;
  coverage?: TitleCoverage;
  as_of?: TitleDates;
}
