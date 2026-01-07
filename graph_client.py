"""
Client per Microsoft Graph API
Permette di convertire Email in Object ID (Graph ID) per utenti e gruppi
"""

import requests
from typing import Optional, Dict
from auth import PowerBIAuth
import os

class GraphClient:
    """Client per interagire con Microsoft Graph API"""

    def __init__(self, auth: Optional[PowerBIAuth] = None):
        """
        Inizializza il client Graph
        Se presenti GRAPH_CLIENT_ID e GRAPH_CLIENT_SECRET nel .env, usa quelli.
        Altrimenti usa le stesse credenziali di Power BI.
        """
        self.base_url = "https://graph.microsoft.com/v1.0"
        self.graph_scope = ["https://graph.microsoft.com/.default"]
        
        # Controlla se esistono credenziali specifiche per Graph
        graph_client_id = os.getenv('GRAPH_CLIENT_ID')
        graph_client_secret = os.getenv('GRAPH_CLIENT_SECRET')
        
        if graph_client_id and graph_client_secret:
            print("GraphClient: Utilizzo credenziali dedicate per Graph API")
            # Crea un'istanza Auth dedicata
            self.auth = PowerBIAuth(
                client_id=graph_client_id,
                client_secret=graph_client_secret
            )
        else:
            print("GraphClient: Utilizzo credenziali condivise con Power BI")
            self.auth = auth or PowerBIAuth()

    def _get_graph_token(self) -> str:
        """Ottiene un token specifico per MS Graph"""
        # Se abbiamo un'auth dedicata, l'app è già configurata per quella
        try:
            result = self.auth.app.acquire_token_silent(self.graph_scope, account=None)
            
            if not result:
                result = self.auth.app.acquire_token_for_client(scopes=self.graph_scope)
                
            if "access_token" in result:
                return result["access_token"]
            else:
                raise Exception(f"Errore token: {result.get('error_description')}")
        except Exception as e:
            raise Exception(f"Impossibile ottenere token Graph: {e}")

    def _make_request(self, endpoint: str) -> Dict:
        """Esegue una richiesta GET a Graph API"""
        token = self._get_graph_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        url = f"{self.base_url}{endpoint}"
        response = requests.get(url, headers=headers)
        
        if response.status_code >= 400:
            raise Exception(f"Errore Graph API {response.status_code}: {response.text}")
            
        return response.json()

    def get_user_id(self, email: str) -> Optional[str]:
        """
        Trova l'Object ID di un utente data la sua email (UserPrincipalName)
        """
        try:
            # Filtra per userPrincipalName
            endpoint = f"/users?$filter=userPrincipalName eq '{email}'&$select=id"
            result = self._make_request(endpoint)
            
            users = result.get('value', [])
            if users:
                return users[0]['id']
            return None
        except Exception as e:
            print(f"Errore lookup utente {email}: {e}")
            return None

    def get_group_id(self, name: str) -> Optional[str]:
        """
        Trova l'Object ID di un gruppo dato il suo nome
        """
        try:
            # Filtra per displayName
            endpoint = f"/groups?$filter=displayName eq '{name}'&$select=id"
            result = self._make_request(endpoint)
            
            groups = result.get('value', [])
            if groups:
                return groups[0]['id']
            return None
        except Exception as e:
            print(f"Errore lookup gruppo {name}: {e}")
            return None

    def get_all_groups(self, top: int = 500) -> list:
        """Ottiene la lista dei gruppi AD"""
        try:
            endpoint = f"/groups?$top={top}&$select=id,displayName,description,groupTypes"
            result = self._make_request(endpoint)
            return result.get('value', [])
        except Exception as e:
            print(f"Errore get_all_groups: {e}")
            return []

    def get_group_members(self, group_id: str) -> list:
        """Ottiene i membri di un gruppo"""
        try:
            endpoint = f"/groups/{group_id}/members?$select=id,displayName,userPrincipalName,mail,userType"
            result = self._make_request(endpoint)
            return result.get('value', [])
        except Exception as e:
            print(f"Errore get_group_members: {e}")
            return []

if __name__ == "__main__":
    # Test
    try:
        client = GraphClient()
        print("Client Graph inizializzato.")
    except Exception as e:
        print(f"Errore init: {e}")
