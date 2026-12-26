import { Transport, type ClientOptions } from "./transport.ts";
import type {
  PappersAssociation,
  PappersAssociationParams,
  PappersComptes,
  PappersComptesParams,
  PappersDirigeant,
  PappersDocument,
  PappersEntreprise,
  PappersEntrepriseParams,
  PappersPage,
  PappersPublication,
  PappersRecherche,
  PappersRechercheDirigeantsParams,
  PappersRechercheDocumentsParams,
  PappersRechercheParams,
  PappersRecherchePublicationsParams,
  PappersSuggestions,
  PappersSuggestionsParams,
  PappersSuiviJetons,
} from "./types.ts";

/** `siret` for 14 digits, `siren` otherwise. */
function companyQuery(identifier: string): { siren: string } | { siret: string } {
  return identifier.replace(/\s/g, "").length === 14 ? { siret: identifier } : { siren: identifier };
}

/** Client compatible with the Pappers v2 API. Not affiliated with Pappers. */
export class PappersClient {
  readonly #transport: Transport;

  constructor(options: ClientOptions) {
    this.#transport = new Transport(options, "https://compat.entreprise.dev/v2", (apiKey) => ({ "api-key": apiKey }));
  }

  /** When both identifiers are given, `siret` takes precedence. */
  async entreprise(params: PappersEntrepriseParams): Promise<PappersEntreprise> {
    return this.#transport.json({ path: "/entreprise", query: params, idempotent: false });
  }

  async recherche(params: PappersRechercheParams): Promise<PappersRecherche> {
    return this.#transport.json({ path: "/recherche", query: params, idempotent: false });
  }

  async searchDirectors(params: PappersRechercheDirigeantsParams): Promise<PappersPage<PappersDirigeant>> {
    return this.#transport.json({ path: "/recherche-dirigeants", query: params, idempotent: false });
  }

  async searchPublications(params: PappersRecherchePublicationsParams): Promise<PappersPage<PappersPublication>> {
    return this.#transport.json({ path: "/recherche-publications", query: params, idempotent: false });
  }

  /** The documents filed by one company. */
  async searchDocuments(params: PappersRechercheDocumentsParams): Promise<PappersPage<PappersDocument>> {
    return this.#transport.json({ path: "/recherche-documents", query: params, idempotent: false });
  }

  /** The annual accounts, line by line, by fiscal year. */
  async comptes(params: PappersComptesParams): Promise<PappersComptes> {
    return this.#transport.json({ path: "/entreprise/comptes", query: params, idempotent: false });
  }

  async association(params: PappersAssociationParams): Promise<PappersAssociation> {
    return this.#transport.json({ path: "/association", query: params, idempotent: false });
  }

  async suggestions(params: PappersSuggestionsParams): Promise<PappersSuggestions> {
    return this.#transport.json({ path: "/suggestions", query: params });
  }

  async suiviJetons(): Promise<PappersSuiviJetons> {
    return this.#transport.json({ path: "/suivi-jetons" });
  }

  /** Takes a SIREN or a SIRET. Returns the PDF bytes of the latest articles, or of those of the given year. */
  async documentStatuts(identifier: string, options: { annee?: number } = {}): Promise<Uint8Array> {
    return this.#pdf("/document/statuts", { ...companyQuery(identifier), ...options });
  }

  /** Takes a SIREN or a SIRET. Returns the PDF bytes of the latest accounts, or of the given fiscal year. */
  async documentComptesAnnuels(identifier: string, options: { annee?: number } = {}): Promise<Uint8Array> {
    return this.#pdf("/document/comptes-annuels", { ...companyQuery(identifier), ...options });
  }

  /** Returns the PDF bytes of the filing whose `token` was listed by `entreprise`. */
  async documentTelechargement(token: string): Promise<Uint8Array> {
    return this.#pdf("/document/telechargement", { token });
  }

  /** Takes a SIREN or a SIRET. Returns the PDF bytes of the Entreprise.dev company summary. */
  async extraitPappers(identifier: string): Promise<Uint8Array> {
    return this.#pdf("/document/extrait_pappers", companyQuery(identifier));
  }

  /** Takes a SIREN or a SIRET. Returns the PDF bytes of the same summary, which is not the official INPI extract. */
  async extraitInpi(identifier: string): Promise<Uint8Array> {
    return this.#pdf("/document/extrait_inpi", companyQuery(identifier));
  }

  /** Returns the PDF bytes for the head office of a SIREN, or for the establishment of a SIRET. */
  async avisSituationInsee(identifier: string): Promise<Uint8Array> {
    return this.#pdf("/document/avis_situation_insee", companyQuery(identifier));
  }

  #pdf(path: string, query: object): Promise<Uint8Array> {
    return this.#transport.bytes({ path, query, idempotent: false }, "application/pdf");
  }
}
