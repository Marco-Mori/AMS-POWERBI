"""
Modulo per l'autenticazione con Service Principal di Azure AD
per accedere alle API di Power BI Admin
"""

import msal
from typing import Optional
import os
from dotenv import load_dotenv


class PowerBIAuth:
    """Gestisce l'autenticazione al servizio Power BI tramite Service Principal"""

    def __init__(self, tenant_id: Optional[str] = None,
                 client_id: Optional[str] = None,
                 client_secret: Optional[str] = None):
        """
        Inizializza il gestore di autenticazione

        Args:
            tenant_id: ID del tenant Azure AD
            client_id: ID del Service Principal
            client_secret: Secret del Service Principal
        """
        # Carica variabili d'ambiente
        load_dotenv()

        self.tenant_id = tenant_id or os.getenv('TENANT_ID')
        self.client_id = client_id or os.getenv('CLIENT_ID')
        self.client_secret = client_secret or os.getenv('CLIENT_SECRET')
        self.scope = [os.getenv('POWER_BI_SCOPE', 'https://analysis.windows.net/powerbi/api/.default')]

        # Validazione parametri
        if not all([self.tenant_id, self.client_id, self.client_secret]):
            raise ValueError(
                "Credenziali mancanti. Assicurati di aver configurato "
                "TENANT_ID, CLIENT_ID e CLIENT_SECRET nel file .env"
            )

        # Authority URL per Azure AD
        self.authority = f"https://login.microsoftonline.com/{self.tenant_id}"

        # Client MSAL per autenticazione
        self.app = msal.ConfidentialClientApplication(
            client_id=self.client_id,
            client_credential=self.client_secret,
            authority=self.authority
        )

        self._token = None

    def get_access_token(self) -> str:
        """
        Ottiene un access token valido per le API di Power BI

        Returns:
            str: Access token JWT

        Raises:
            Exception: Se l'autenticazione fallisce
        """
        # Prova prima a usare la cache del token
        result = self.app.acquire_token_silent(self.scope, account=None)

        if not result:
            # Se non c'è token in cache, ne richiede uno nuovo
            result = self.app.acquire_token_for_client(scopes=self.scope)

        if "access_token" in result:
            self._token = result["access_token"]
            return self._token
        else:
            error_desc = result.get("error_description", "Errore sconosciuto")
            raise Exception(f"Autenticazione fallita: {error_desc}")

    def get_auth_header(self) -> dict:
        """
        Ottiene l'header di autorizzazione per le richieste HTTP

        Returns:
            dict: Header con Bearer token
        """
        token = self.get_access_token()
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    def validate_token(self) -> bool:
        """
        Verifica se il token corrente è valido

        Returns:
            bool: True se il token è valido
        """
        try:
            token = self.get_access_token()
            return bool(token)
        except Exception:
            return False


if __name__ == "__main__":
    # Test dell'autenticazione
    try:
        auth = PowerBIAuth()
        token = auth.get_access_token()
        print("✓ Autenticazione riuscita!")
        print(f"Token ottenuto (primi 50 caratteri): {token[:50]}...")
    except Exception as e:
        print(f"✗ Errore di autenticazione: {e}")
