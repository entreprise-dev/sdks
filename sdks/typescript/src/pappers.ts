import { Transport, type ClientOptions } from "./transport.ts";
import type {
  PappersDirigeant,
  PappersEntreprise,
  PappersEntrepriseParams,
  PappersPage,
  PappersPublication,
  PappersRecherche,
  PappersRechercheDirigeantsParams,
  PappersRechercheParams,
  PappersRecherchePublicationsParams,
  PappersSuggestions,
  PappersSuggestionsParams,
  PappersSuiviJetons,
} from "./types.ts";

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

  async suggestions(params: PappersSuggestionsParams): Promise<PappersSuggestions> {
    return this.#transport.json({ path: "/suggestions", query: params });
  }

  async suiviJetons(): Promise<PappersSuiviJetons> {
    return this.#transport.json({ path: "/suivi-jetons" });
  }

  /** Returns the PDF bytes. */
  async documentStatuts(siren: string): Promise<Uint8Array> {
    return this.#pdf("/document/statuts", { siren });
  }

  /** Returns the PDF bytes of the latest accounts, or of the given fiscal year. */
  async documentComptesAnnuels(siren: string, options: { annee?: number } = {}): Promise<Uint8Array> {
    return this.#pdf("/document/comptes-annuels", { siren, ...options });
  }

  /** Returns the PDF bytes of the filing whose `token` was listed by `entreprise`. */
  async documentTelechargement(token: string): Promise<Uint8Array> {
    return this.#pdf("/document/telechargement", { token });
  }

  /** Returns the PDF bytes of the Entreprise.dev company summary. */
  async extraitPappers(siren: string): Promise<Uint8Array> {
    return this.#pdf("/document/extrait_pappers", { siren });
  }

  /** Returns the PDF bytes of the same summary, which is not the official INPI extract. */
  async extraitInpi(siren: string): Promise<Uint8Array> {
    return this.#pdf("/document/extrait_inpi", { siren });
  }

  /** Returns the PDF bytes. */
  async avisSituationInsee(siren: string): Promise<Uint8Array> {
    return this.#pdf("/document/avis_situation_insee", { siren });
  }

  #pdf(path: string, query: object): Promise<Uint8Array> {
    return this.#transport.bytes({ path, query, idempotent: false }, "application/pdf");
  }
}
