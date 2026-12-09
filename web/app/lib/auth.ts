import Keycloak from "keycloak-js";

interface AuthConfig {
  url: string;
  realm: string;
  clientId: string;
}

// Токен ТЕК жадта (Keycloak данасының ішінде) сақталады — localStorage қолданылмайды.
let kcInstance: Keycloak | null = null;
let initPromise: Promise<boolean> | null = null;

async function fetchAuthConfig(): Promise<AuthConfig> {
  const res = await fetch("/api/auth/config", { cache: "no-store" });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}: Keycloak баптауын жүктеу мүмкін емес`);
  }
  return (await res.json()) as AuthConfig;
}

export async function initAuth(): Promise<boolean> {
  if (initPromise) {
    return initPromise;
  }

  initPromise = (async () => {
    const cfg = await fetchAuthConfig();
    const kc = new Keycloak({
      url: cfg.url,
      realm: cfg.realm,
      clientId: cfg.clientId,
    });
    const authenticated = await kc.init({
      onLoad: "check-sso",
      pkceMethod: "S256",
      checkLoginIframe: false,
    });
    kcInstance = kc;
    return authenticated;
  })().catch((err) => {
    initPromise = null;
    throw err;
  });

  return initPromise;
}

export async function login(): Promise<void> {
  if (!kcInstance) {
    await initAuth();
  }
  if (!kcInstance) {
    throw new Error("Keycloak клиенті дайын емес");
  }
  await kcInstance.login({ redirectUri: window.location.origin });
}

export async function logout(): Promise<void> {
  if (!kcInstance) {
    return;
  }
  await kcInstance.logout({ redirectUri: window.location.origin });
}

export async function getFreshToken(): Promise<string> {
  if (!kcInstance || !kcInstance.authenticated) {
    throw new Error("Жүйеге кіру қажет");
  }
  await kcInstance.updateToken(30);
  if (!kcInstance.token) {
    throw new Error("Токен алынбады");
  }
  return kcInstance.token;
}
