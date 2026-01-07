"""
Client per le API Admin di Power BI
Gestisce tutte le operazioni CRUD per workspace, app, report e utenti
"""

import requests
import time
from typing import List, Dict, Optional, Any
from auth import PowerBIAuth
import os
from dotenv import load_dotenv


class PowerBIClient:
    """Client per interagire con le API Admin di Power BI"""

    def __init__(self, auth: Optional[PowerBIAuth] = None):
        """
        Inizializza il client Power BI

        Args:
            auth: Istanza di PowerBIAuth. Se None, ne crea una nuova
        """
        load_dotenv()
        self.auth = auth or PowerBIAuth()
        self.base_url = os.getenv('POWER_BI_API_URL', 'https://api.powerbi.com/v1.0/myorg')

    def _make_request(self, method: str, endpoint: str,
                      params: Optional[Dict] = None,
                      json_data: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Effettua una richiesta HTTP alle API di Power BI
        Gestisce automaticamente il Rate Limiting (429)
        """
        url = f"{self.base_url}{endpoint}"
        
        max_retries = 5
        retry_delay = 5

        for attempt in range(max_retries + 1):
            headers = self.auth.get_auth_header()
            
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=json_data
            )

            if response.status_code == 429:
                # Gestione Rate Limiting
                retry_after = int(response.headers.get('Retry-After', retry_delay))
                print(f"Rate limit raggiunto (429). Attesa di {retry_after} secondi...")
                time.sleep(retry_after + 1) # Aggiungo 1 secondo di sicurezza
                continue

            if response.status_code >= 400:
                raise Exception(
                    f"Errore API {response.status_code}: {response.text}"
                )

            # Alcune API non ritornano contenuto (es. DELETE)
            if response.status_code == 204 or not response.content:
                return {"success": True}

            return response.json()
        
        raise Exception("Max retries exceeded for 429")

    # ==================== WORKSPACE (GROUPS) ====================

    def _get_paged_results(self, endpoint: str, chunk_size: int = 100, top_limit: Optional[int] = None) -> List[Dict]:
        """
        Helper per gestire la paginazione manuale con chunk di dimensione fissa
        """
        results = []
        skip = 0
        
        while True:
            # Calcola quanti elementi chiedere in questo batch
            current_top = chunk_size
            if top_limit and (len(results) + chunk_size > top_limit):
                current_top = top_limit - len(results)
                if current_top <= 0:
                    break
            
            params = {
                '$top': current_top,
                '$skip': skip
            }
            
            try:
                response = self._make_request('GET', endpoint, params=params)
                batch = response.get('value', [])
                
                if not batch:
                    break
                    
                results.extend(batch)
                
                # Se abbiamo ricevuto meno elementi del richiesto, è l'ultima pagina
                if len(batch) < current_top:
                    break
                    
                skip += len(batch)
                
                # Controllo limite totale
                if top_limit and len(results) >= top_limit:
                    break
                    
            except Exception as e:
                # Se fallisce la paginazione, prova fallback senza parametri se è la prima richiesta
                if skip == 0:
                    print(f"Paginazione fallita ({e}), tentativo senza parametri...")
                    response = self._make_request('GET', endpoint)
                    return response.get('value', [])
                raise e

        return results

    # ==================== WORKSPACE (GROUPS) ====================

    def get_all_workspaces(self, top: int = 500) -> List[Dict]:
        """
        Ottiene tutti i workspace del tenant (richiede privilegi admin)

        Args:
            top: Numero massimo di risultati (default 300)

        Returns:
            List[Dict]: Lista di workspace
        """
        # Richiesta diretta con parametro top come richiesto
        params = {'$top': top}
        
        result = self._make_request(
            'GET',
            '/admin/groups',
            params=params
        )
        return result.get('value', [])

    def create_workspace(self, name: str) -> Dict:
        """
        Crea un nuovo workspace (V2)
        
        Args:
            name: Nome del workspace
            
        Returns:
            Dict: Dati del workspace creato
        """
        data = {
            "name": name
        }
        # Aggiungi query param workspaceV2=True per forzare V2 (default ormai ovunque)
        return self._make_request('POST', '/groups?workspaceV2=True', json_data=data)

    def delete_workspace(self, workspace_id: str) -> Dict:
        """
        Elimina un workspace.
        Prova prima come membro (/groups), se fallisce prova come Admin (/admin/groups).

        Args:
            workspace_id: ID del workspace
        """
        try:
            # Tentativo 1: endpoint standard (se il SP è admin del workspace)
            return self._make_request('DELETE', f'/groups/{workspace_id}')
        except Exception as e:
            print(f"Delete via /groups fallito ({e}), tentativo via Admin API...")
            # Tentativo 2: endpoint Admin (se il SP è Tenant Admin ma non membro)
            return self._make_request('DELETE', f'/admin/groups/{workspace_id}')

    def update_workspace(self, workspace_id: str, new_name: str, description: Optional[str] = None) -> Dict:
        """
        Aggiorna il nome e/o la descrizione di un workspace.

        Args:
            workspace_id: ID del workspace
            new_name: Nuovo nome del workspace
            description: Nuova descrizione (opzionale)

        Returns:
            Dict: Risposta dell'API
        """
        data = {
            "name": new_name
        }
        if description is not None:
            data["description"] = description

        return self._make_request('PATCH', f'/groups/{workspace_id}', json_data=data)

    def get_workspace_users(self, workspace_id: str) -> List[Dict]:
        """
        Ottiene tutti gli utenti di un workspace specifico

        Args:
            workspace_id: ID del workspace

        Returns:
            List[Dict]: Lista di utenti con i loro ruoli
        """
        result = self._make_request(
            'GET',
            f'/admin/groups/{workspace_id}/users'
        )
        return result.get('value', [])

    def add_user_to_workspace(self, workspace_id: str,
                              email: str,
                              role: str,
                              principal_type: str = "User") -> Dict:
        """
        Aggiunge un utente o gruppo a un workspace

        Args:
            workspace_id: ID del workspace
            email: Email dell'utente o nome del gruppo
            role: Ruolo (Admin, Member, Contributor, Viewer)
            principal_type: Tipo (User, Group, App)

        Returns:
            Dict: Risposta dell'API
        """
        data = {
            "identifier": email,
            "groupUserAccessRight": role,
            "principalType": principal_type
        }

        return self._make_request(
            'POST',
            f'/admin/groups/{workspace_id}/users',
            json_data=data
        )

    def remove_user_from_workspace(self, workspace_id: str, user_email: str) -> Dict:
        """
        Rimuove un utente da un workspace

        Args:
            workspace_id: ID del workspace
            user_email: Email dell'utente

        Returns:
            Dict: Risposta dell'API
        """
        return self._make_request(
            'DELETE',
            f'/admin/groups/{workspace_id}/users/{user_email}'
        )

    def update_user_in_workspace(self, workspace_id: str,
                                  email: str,
                                  role: str,
                                  principal_type: str = "User") -> Dict:
        """
        Aggiorna i permessi di un utente in un workspace

        Args:
            workspace_id: ID del workspace
            email: Email dell'utente
            role: Nuovo ruolo (Admin, Member, Contributor, Viewer)
            principal_type: Tipo (User, Group, App)

        Returns:
            Dict: Risposta dell'API
        """
        data = {
            "identifier": email,
            "groupUserAccessRight": role,
            "principalType": principal_type
        }

        return self._make_request(
            'PUT',
            f'/groups/{workspace_id}/users',
            json_data=data
        )

    # ==================== REPORTS ====================

    def get_all_reports(self, top: int = 500) -> List[Dict]:
        """
        Ottiene tutti i report del tenant (richiede privilegi admin)

        Args:
            top: Numero massimo di risultati (default 300)

        Returns:
            List[Dict]: Lista di report
        """
        params = {'$top': top}
        
        result = self._make_request(
            'GET',
            '/admin/reports',
            params=params
        )
        return result.get('value', [])

    def get_workspace_reports(self, workspace_id: str) -> List[Dict]:
        """
        Ottiene tutti i report di un workspace specifico

        Args:
            workspace_id: ID del workspace

        Returns:
            List[Dict]: Lista di report
        """
        result = self._make_request(
            'GET',
            f'/groups/{workspace_id}/reports'
        )
        return result.get('value', [])

    # ==================== APPS ====================

    def get_all_apps(self, top: Optional[int] = 500) -> List[Dict]:
        """
        Ottiene tutte le app del tenant (richiede privilegi admin)
        """
        return self._get_paged_results('/admin/apps', chunk_size=100, top_limit=top)

    def get_app_users(self, app_id: str) -> List[Dict]:
        """
        Ottiene gli utenti che hanno accesso a un'app

        Args:
            app_id: ID dell'app

        Returns:
            List[Dict]: Lista di utenti con accesso all'app
        """
        result = self._make_request(
            'GET',
            f'/admin/apps/{app_id}/users'
        )
        return result.get('value', [])

    # ==================== USER ACCESS ====================

    def get_user_artifact_access(self, user_id: str) -> Dict:
        """
        Ottiene tutti gli artefatti Power BI a cui un utente ha accesso
        Nota: Richiede il Graph ID (Object ID) dell'utente.
        """
        return self._make_request(
            'GET',
            f'/admin/users/{user_id}/artifactAccess'
        )

    # ==================== BATCH OPERATIONS ====================

    def batch_add_users_to_workspace(self, workspace_id: str,
                                      users: List[Dict]) -> List[Dict]:
        """
        Aggiunge più utenti a un workspace in batch

        Args:
            workspace_id: ID del workspace
            users: Lista di dizionari con 'email', 'role', 'principal_type'

        Returns:
            List[Dict]: Risultati delle operazioni
        """
        results = []
        for user in users:
            try:
                result = self.add_user_to_workspace(
                    workspace_id,
                    user['email'],
                    user.get('role', 'Viewer'),
                    user.get('principal_type', 'User')
                )
                results.append({
                    'email': user['email'],
                    'status': 'success',
                    'result': result
                })
            except Exception as e:
                results.append({
                    'email': user['email'],
                    'status': 'error',
                    'error': str(e)
                })
        return results

    def batch_remove_users_from_workspace(self, workspace_id: str,
                                           user_emails: List[str]) -> List[Dict]:
        """
        Rimuove più utenti da un workspace in batch

        Args:
            workspace_id: ID del workspace
            user_emails: Lista di email degli utenti

        Returns:
            List[Dict]: Risultati delle operazioni
        """
        results = []
        for email in user_emails:
            try:
                result = self.remove_user_from_workspace(workspace_id, email)
                results.append({
                    'email': email,
                    'status': 'success',
                    'result': result
                })
            except Exception as e:
                results.append({
                    'email': email,
                    'status': 'error',
                    'error': str(e)
                })
        return results


if __name__ == "__main__":
    # Test del client
    try:
        client = PowerBIClient()

        print("Test connessione alle API Power BI...")

        # Test: ottieni workspace
        print("\n1. Recupero workspace...")
        workspaces = client.get_all_workspaces()
        print(f"✓ Trovati {len(workspaces)} workspace")

        if workspaces:
            print(f"  Primo workspace: {workspaces[0].get('name', 'N/A')}")

        # Test: ottieni report
        print("\n2. Recupero report...")
        reports = client.get_all_reports()
        print(f"✓ Trovati {len(reports)} report")

        # Test: ottieni app
        print("\n3. Recupero app...")
        apps = client.get_all_apps()
        print(f"✓ Trovate {len(apps)} app")

        print("\n✓ Tutti i test completati con successo!")

    except Exception as e:
        print(f"\n✗ Errore durante i test: {e}")
