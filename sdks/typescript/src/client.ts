import { Transport, type ClientOptions, type ExportStream } from "./transport.ts";
import type {
  AccountUsage,
  AlertDelivery,
  AnnualAccountsResponse,
  ApiResponse,
  Association,
  AssociationSearchParams,
  AssociationsResponse,
  BodaccListOptions,
  BodaccNotice,
  BulkWatchParams,
  BulkWatchResult,
  CompanyCard,
  CompanyCompliance,
  CompanyContracts,
  CompanyGroup,
  CompanyHistory,
  CompanyIp,
  CompanyProfile,
  CompanyProperties,
  CompanySignals,
  CompanySignalsOptions,
  CourtDecisionsOptions,
  DatasetPageOptions,
  CourtDecisionsResponse,
  CreateAlertParams,
  CreatedWebhook,
  CreateWatchParams,
  CreateWebhookParams,
  Deleted,
  Director,
  DownloadableDocument,
  Establishment,
  EstablishmentsResponse,
  ExportParams,
  FinancialAccount,
  GetCompanyOptions,
  LocalDataResponse,
  OutreachCompany,
  SavedAlert,
  SearchParams,
  SearchResponse,
  Watch,
  Webhook,
} from "./types.ts";

function digits(value: string, length: number, label: string): string {
  if (!new RegExp(`^\\d{${length}}$`).test(value)) throw new TypeError(`${label} must be exactly ${length} digits`);
  return value;
}

function rnaNumber(value: string): string {
  const rna = value.trim().toUpperCase();
  if (!/^W[0-9A-Z]{2}\d{7}$/.test(rna)) {
    throw new TypeError("id must be an RNA number, such as W751234567: for a SIREN, use PappersClient.association");
  }
  return rna;
}

const companyPath = (siren: string, section = "") => `/companies/${digits(siren, 9, "siren")}${section}`;

/** Native `/v1` client. */
export class EntrepriseClient {
  readonly #transport: Transport;

  constructor(options: ClientOptions) {
    this.#transport = new Transport(options, "https://api.entreprise.dev/v1", (apiKey) => ({
      authorization: `Bearer ${apiKey}`,
    }));
  }

  async getCompany(siren: string, options: GetCompanyOptions = {}): Promise<ApiResponse<CompanyProfile>> {
    return this.#transport.json({ path: companyPath(siren), query: options, idempotent: false });
  }

  async getEstablishment(siret: string): Promise<ApiResponse<Establishment>> {
    return this.#transport.json({ path: `/establishments/${digits(siret, 14, "siret")}`, idempotent: false });
  }

  /** Every establishment, open or closed, head office first. */
  async establishments(siren: string, options: DatasetPageOptions = {}): Promise<EstablishmentsResponse> {
    return this.#transport.json({ path: companyPath(siren, "/establishments"), query: options, idempotent: false });
  }

  /** `q` is optional: filters alone are a valid prospection query. */
  async search(params: SearchParams = {}): Promise<SearchResponse> {
    return this.#transport.json({ path: "/search", query: params, idempotent: false });
  }

  /** 1 to 100 SIRENs. Companies that are not found are omitted from `data`. */
  async batchCompanies(sirens: readonly string[]): Promise<ApiResponse<CompanyProfile[]>> {
    const body = { sirens: sirens.map((siren) => digits(siren, 9, "siren")) };
    return this.#transport.json({ path: "/companies/batch", method: "POST", body, idempotent: false });
  }

  /** Leaving the loop early closes the connection. */
  streamProspectionExport(params: ExportParams = {}): ExportStream<CompanyCard> {
    return this.#transport.ndjson({
      path: "/prospection/export",
      query: { ...params, format: "ndjson" },
      idempotent: false,
    });
  }

  /** Known opt-outs, natural persons and non-employer property SCIs are excluded. */
  streamOutreachExport(params: ExportParams = {}): ExportStream<OutreachCompany> {
    return this.#transport.ndjson({
      path: "/prospection/export",
      query: { ...params, format: "outreach_jsonl" },
      idempotent: false,
    });
  }

  async getDirectors(siren: string): Promise<ApiResponse<Director[]>> {
    return this.#transport.json({ path: companyPath(siren, "/directors"), idempotent: false });
  }

  async getFinancials(siren: string): Promise<ApiResponse<FinancialAccount[]>> {
    return this.#transport.json({ path: companyPath(siren, "/financials"), idempotent: false });
  }

  /** Accounts filed with the INPI, line by line. A confidential filing is listed without its figures. */
  async getCompanyAnnualAccounts(siren: string): Promise<AnnualAccountsResponse> {
    return this.#transport.json({ path: companyPath(siren, "/accounts"), idempotent: false });
  }

  /** Takes an RNA number: `W`, a 2-character department code and 7 digits. */
  async getAssociation(id: string): Promise<ApiResponse<Association>> {
    return this.#transport.json({ path: `/associations/${rnaNumber(id)}`, idempotent: false });
  }

  /** Associations by name or purpose. */
  async searchAssociations(params: AssociationSearchParams): Promise<AssociationsResponse> {
    return this.#transport.json({ path: "/associations/search", query: params, idempotent: false });
  }

  /** Newest first. Pass `meta.next_cursor` as `cursor` to read the full history. */
  async getBodacc(siren: string, options: BodaccListOptions = {}): Promise<ApiResponse<BodaccNotice[]>> {
    return this.#transport.json({ path: companyPath(siren, "/bodacc"), query: options, idempotent: false });
  }

  /** Land parcels and premises owned by the company (DGFiP). */
  async getProperties(siren: string, options: DatasetPageOptions = {}): Promise<LocalDataResponse<CompanyProperties>> {
    return this.#transport.json({ path: companyPath(siren, "/properties"), query: options, idempotent: false });
  }

  /** Public contracts won or awarded by the company (DECP). */
  async getContracts(siren: string, options: DatasetPageOptions = {}): Promise<LocalDataResponse<CompanyContracts>> {
    return this.#transport.json({ path: companyPath(siren, "/contracts"), query: options, idempotent: false });
  }

  /** Past SIRENE values and establishment successions. */
  async getHistory(siren: string, options: DatasetPageOptions = {}): Promise<LocalDataResponse<CompanyHistory>> {
    return this.#transport.json({ path: companyPath(siren, "/history"), query: options, idempotent: false });
  }

  /** Parents and consolidated subsidiaries (GLEIF level 2). */
  async getGroup(siren: string, options: DatasetPageOptions = {}): Promise<LocalDataResponse<CompanyGroup>> {
    return this.#transport.json({ path: companyPath(siren, "/group"), query: options, idempotent: false });
  }

  /** Annuaire flags, JADE, FINESS, HATVP, CNIL DPO, KALI and AMF/ACPR blacklist. */
  async getCompliance(siren: string, options: DatasetPageOptions = {}): Promise<LocalDataResponse<CompanyCompliance>> {
    return this.#transport.json({ path: companyPath(siren, "/compliance"), query: options, idempotent: false });
  }

  /** INPI trademarks, patents and designs. */
  async getIp(siren: string, options: DatasetPageOptions = {}): Promise<LocalDataResponse<CompanyIp>> {
    return this.#transport.json({ path: companyPath(siren, "/ip"), query: options, idempotent: false });
  }

  /** Pass a filing's `download_token` to `downloadDocument` within 15 minutes. */
  async getDocuments(siren: string): Promise<ApiResponse<DownloadableDocument[]>> {
    return this.#transport.json({ path: companyPath(siren, "/documents"), idempotent: false });
  }

  /** Returns the PDF bytes of a filing listed by `getDocuments`. */
  async downloadDocument(token: string): Promise<Uint8Array> {
    return this.#transport.bytes({ path: "/documents/download", query: { token }, idempotent: false }, "application/pdf");
  }

  async getCompanySignals(siren: string, options: CompanySignalsOptions = {}): Promise<ApiResponse<CompanySignals>> {
    return this.#transport.json({ path: companyPath(siren, "/signals"), query: options, idempotent: false });
  }

  async getCourtDecisions(siren: string, options: CourtDecisionsOptions = {}): Promise<CourtDecisionsResponse> {
    return this.#transport.json({ path: companyPath(siren, "/court-decisions"), query: options, idempotent: false });
  }

  /** Returns the PDF bytes of the company summary. */
  async downloadFichePdf(siren: string): Promise<Uint8Array> {
    return this.#transport.bytes({ path: companyPath(siren, "/fiche.pdf"), idempotent: false }, "application/pdf");
  }

  /** Returns the PDF bytes of the SIRENE status notice. */
  async downloadAvisSirenePdf(siren: string): Promise<Uint8Array> {
    return this.#transport.bytes({ path: companyPath(siren, "/avis-sirene.pdf"), idempotent: false }, "application/pdf");
  }

  async listWebhooks(): Promise<ApiResponse<Webhook[]>> {
    return this.#transport.json({ path: "/webhooks" });
  }

  /** The signing secret is only returned by this call. */
  async createWebhook(params: CreateWebhookParams): Promise<ApiResponse<CreatedWebhook>> {
    return this.#transport.json({ path: "/webhooks", method: "POST", body: params, idempotent: false });
  }

  async deleteWebhook(id: string): Promise<ApiResponse<Deleted>> {
    return this.#transport.json({ path: `/webhooks/${encodeURIComponent(id)}`, method: "DELETE", idempotent: false });
  }

  async listWatches(): Promise<ApiResponse<Watch[]>> {
    return this.#transport.json({ path: "/watches" });
  }

  /** Watching a company again moves it to the given webhook or email address. */
  async createWatch(params: CreateWatchParams): Promise<ApiResponse<Watch>> {
    const body = { ...params, siren: digits(params.siren, 9, "siren") };
    return this.#transport.json({ path: "/watches", method: "POST", body, idempotent: false });
  }

  async deleteWatch(siren: string): Promise<ApiResponse<Deleted>> {
    return this.#transport.json({ path: `/watches/${digits(siren, 9, "siren")}`, method: "DELETE", idempotent: false });
  }

  /** Watches 1 to 100 companies at once. */
  async watchCompaniesBulk(params: BulkWatchParams): Promise<ApiResponse<BulkWatchResult>> {
    const body = { ...params, sirens: params.sirens.map((siren) => digits(siren, 9, "siren")) };
    return this.#transport.json({ path: "/watches/bulk", method: "POST", body, idempotent: false });
  }

  async listAlerts(): Promise<ApiResponse<SavedAlert[]>> {
    return this.#transport.json({ path: "/alerts" });
  }

  async createAlert(params: CreateAlertParams): Promise<ApiResponse<SavedAlert>> {
    return this.#transport.json({ path: "/alerts", method: "POST", body: params, idempotent: false });
  }

  async deleteAlert(id: string): Promise<ApiResponse<Deleted>> {
    return this.#transport.json({ path: `/alerts/${encodeURIComponent(id)}`, method: "DELETE", idempotent: false });
  }

  /** The latest 50 matches of an alert, with their delivery status. */
  async listAlertDeliveries(id: string): Promise<ApiResponse<AlertDelivery[]>> {
    return this.#transport.json({ path: `/alerts/${encodeURIComponent(id)}/deliveries` });
  }

  async accountUsage(): Promise<ApiResponse<AccountUsage>> {
    return this.#transport.json({ path: "/account/usage" });
  }
}
