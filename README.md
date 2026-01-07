# Power BI Access Manager

Applicativo completo per la gestione centralizzata degli accessi su un tenant Power BI complesso, utilizzando un Service Principal con privilegi amministrativi.

## Caratteristiche Principali

- **Gestione Workspace**: Visualizza tutti i workspace, gestisci utenti e gruppi con interfaccia intuitiva
- **Gestione App**: Visualizza app pubblicate e relativi utenti
- **Gestione Report**: Lista completa di tutti i report del tenant
- **Operazioni Batch**: Aggiungi o rimuovi utenti da multipli workspace contemporaneamente
- **Esportazione Dati**: Esporta liste complete in formato Excel o CSV
- **Selezione Multipla**: Applica modifiche a più risorse selezionate con checkbox
- **Ricerca Avanzata**: Filtra workspace, app e report in tempo reale

## Prerequisiti

1. **Python 3.8 o superiore**
2. **Service Principal Azure AD** configurato come amministratore Power BI
3. **Librerie Python** (installate automaticamente con requirements.txt)

## Configurazione del Service Principal

### 1. Creare il Service Principal in Azure AD

```bash
# Tramite Azure Portal:
# 1. Vai su Azure Active Directory > App registrations > New registration
# 2. Assegna un nome (es. "PowerBI-Admin-SP")
# 3. Copia il Tenant ID e Application (client) ID
# 4. Vai su Certificates & secrets > New client secret
# 5. Copia il Client Secret (sarà visibile solo una volta!)
```

### 2. Configurare i Permessi API

Nel portale Azure, per la tua app registration:

1. Vai su **API permissions**
2. Aggiungi le seguenti permission di **Power BI Service**:
   - `Tenant.Read.All` (Application)
   - `Tenant.ReadWrite.All` (Application)
   - `Workspace.Read.All` (Application)
   - `Workspace.ReadWrite.All` (Application)
3. Clicca su **Grant admin consent**

### 3. Abilitare il Service Principal in Power BI Admin Portal

1. Vai su **Power BI Admin Portal** (https://app.powerbi.com/admin-portal)
2. Vai su **Tenant settings**
3. Abilita **"Allow service principals to use Power BI APIs"**
4. Aggiungi il tuo Service Principal al gruppo abilitato
5. Abilita **"Allow service principals to use read-only admin APIs"**
6. Aggiungi il Service Principal anche a questa impostazione

## Installazione

### 1. Clona o scarica il progetto

```bash
cd "C:\Users\marco.mori\Documents\AMS POWERBI"
```

### 2. Crea un ambiente virtuale (consigliato)

```bash
python -m venv venv

# Attiva l'ambiente virtuale
# Windows:
venv\Scripts\activate

# Linux/Mac:
source venv/bin/activate
```

### 3. Installa le dipendenze

```bash
pip install -r requirements.txt
```

### 4. Configura le credenziali

Copia il file `.env.example` in `.env` e inserisci le tue credenziali:

```bash
copy .env.example .env
```

Modifica il file `.env` con le tue credenziali:

```env
TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
CLIENT_SECRET=your-client-secret-here

POWER_BI_API_URL=https://api.powerbi.com/v1.0/myorg
POWER_BI_SCOPE=https://analysis.windows.net/powerbi/api/.default
```

## Utilizzo

### Avvio dell'Applicazione

```bash
python gui_app.py
```

### Test dell'Autenticazione

Prima di usare l'applicazione completa, verifica che l'autenticazione funzioni:

```bash
python auth.py
```

Output atteso:
```
✓ Autenticazione riuscita!
Token ottenuto (primi 50 caratteri): eyJ0eXAiOiJKV1QiLCJhbGc...
```

### Test del Client API

Verifica la connessione alle API Power BI:

```bash
python powerbi_client.py
```

Output atteso:
```
Test connessione alle API Power BI...

1. Recupero workspace...
✓ Trovati X workspace
  Primo workspace: Nome Workspace

2. Recupero report...
✓ Trovati X report

3. Recupero app...
✓ Trovate X app

✓ Tutti i test completati con successo!
```

## Guida all'Uso dell'Interfaccia

### Tab Workspace

1. **Carica Workspace**: Clicca per recuperare tutti i workspace del tenant
2. **Ricerca**: Filtra workspace per nome in tempo reale
3. **Selezione Workspace**: Clicca su un workspace per vedere i suoi utenti
4. **Gestione Utenti**:
   - **Aggiungi Utenti**: Apre un dialog per aggiungere nuovi utenti/gruppi
   - **Rimuovi Selezionati**: Rimuove gli utenti selezionati (selezione multipla con Ctrl/Shift)
   - **Aggiorna Lista**: Ricarica la lista utenti

### Tab App

1. **Carica App**: Recupera tutte le app pubblicate
2. **Ricerca**: Filtra app per nome
3. **Visualizza Utenti**: Seleziona un'app per vedere chi ha accesso

### Tab Report

1. **Carica Report**: Recupera tutti i report del tenant
2. **Ricerca**: Filtra report per nome
3. **Visualizza Info**: Mostra ID, nome e workspace di appartenenza

### Tab Export & Batch

#### Esportazione Dati

- **Esporta Workspace**: Esporta lista completa workspace in Excel/CSV
- **Esporta App**: Esporta lista app
- **Esporta Report**: Esporta lista report
- **Esporta Tutto**: Crea un file Excel con sheet multipli contenenti tutti i dati

#### Operazioni Batch

1. Vai al tab **Workspace** e seleziona multipli workspace (Ctrl+Click)
2. Torna al tab **Export & Batch**
3. Inserisci:
   - Email utente o nome gruppo
   - Ruolo (Admin, Member, Contributor, Viewer)
   # Power BI Access Manager

   Applicativo completo per la gestione centralizzata degli accessi su un tenant Power BI complesso, utilizzando un Service Principal con privilegi amministrativi.

   ## Caratteristiche Principali

   - **Gestione Workspace**: Visualizza tutti i workspace, gestisci utenti e gruppi con interfaccia intuitiva
   - **Gestione App**: Visualizza app pubblicate e relativi utenti
   - **Gestione Report**: Lista completa di tutti i report del tenant
   - **Operazioni Batch**: Aggiungi o rimuovi utenti da multipli workspace contemporaneamente
   - **Esportazione Dati**: Esporta liste complete in formato Excel o CSV
   - **Selezione Multipla**: Applica modifiche a più risorse selezionate con checkbox
   - **Ricerca Avanzata**: Filtra workspace, app e report in tempo reale

   ## Prerequisiti

   1. **Python 3.8 o superiore**
   2. **Service Principal Azure AD** configurato come amministratore Power BI
   3. **Librerie Python** (installate automaticamente con requirements.txt)

   ## Configurazione del Service Principal

   ### 1. Creare il Service Principal in Azure AD

   ```bash
   # Tramite Azure Portal:
   # 1. Vai su Azure Active Directory > App registrations > New registration
   # 2. Assegna un nome (es. "PowerBI-Admin-SP")
   # 3. Copia il Tenant ID e Application (client) ID
   # 4. Vai su Certificates & secrets > New client secret
   # 5. Copia il Client Secret (sarà visibile solo una volta!)
   ```

   ### 2. Configurare i Permessi API

   Nel portale Azure, per la tua app registration:

   1. Vai su **API permissions**
   2. Aggiungi le seguenti permission di **Power BI Service**:
      - `Tenant.Read.All` (Application)
      - `Tenant.ReadWrite.All` (Application)
      - `Workspace.Read.All` (Application)
      - `Workspace.ReadWrite.All` (Application)
   3. Clicca su **Grant admin consent**

   ### 3. Abilitare il Service Principal in Power BI Admin Portal

   1. Vai su **Power BI Admin Portal** (https://app.powerbi.com/admin-portal)
   2. Vai su **Tenant settings**
   3. Abilita **"Allow service principals to use Power BI APIs"**
   4. Aggiungi il tuo Service Principal al gruppo abilitato
   5. Abilita **"Allow service principals to use read-only admin APIs"**
   6. Aggiungi il Service Principal anche a questa impostazione

   ## Installazione

   ### 1. Clona o scarica il progetto

   ```bash
   cd "C:\Users\marco.mori\Documents\AMS POWERBI"
   ```

   ### 2. Crea un ambiente virtuale (consigliato)

   ```bash
   python -m venv venv

   # Attiva l'ambiente virtuale
   # Windows:
   venv\Scripts\activate

   # Linux/Mac:
   source venv/bin/activate
   ```

   ### 3. Installa le dipendenze

   ```bash
   pip install -r requirements.txt
   ```

   ### 4. Configura le credenziali

   Copia il file `.env.example` in `.env` e inserisci le tue credenziali:

   ```bash
   copy .env.example .env
   ```

   Modifica il file `.env` con le tue credenziali:

   ```ini
   TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
   CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
   CLIENT_SECRET=your-client-secret-here

   POWER_BI_API_URL=https://api.powerbi.com/v1.0/myorg
   POWER_BI_SCOPE=https://analysis.windows.net/powerbi/api/.default
   ```

   ## Utilizzo

   ### Avvio dell'Applicazione

   ```bash
   python gui_app.py
   ```

   ### Test dell'Autenticazione

   Prima di usare l'applicazione completa, verifica che l'autenticazione funzioni:

   ```bash
   python auth.py
   ```

   Output atteso:
   ```
   ✓ Autenticazione riuscita!
   Token ottenuto (primi 50 caratteri): eyJ0eXAiOiJKV1QiLCJhbGc...
   ```

   ### Test del Client API

   Verifica la connessione alle API Power BI:

   ```bash
   python powerbi_client.py
   ```

   Output atteso:
   ```
   Test connessione alle API Power BI...

   1. Recupero workspace...
   ✓ Trovati X workspace
     Primo workspace: Nome Workspace

   2. Recupero report...
   ✓ Trovati X report

   3. Recupero app...
   ✓ Trovate X app

   ✓ Tutti i test completati con successo!
   ```

   ## Guida all'Uso dell'Interfaccia

   ### Tab Workspace

   1. **Carica Workspace**: Clicca per recuperare tutti i workspace del tenant
   2. **Ricerca**: Filtra workspace per nome in tempo reale
   3. **Selezione Workspace**: Clicca su un workspace per vedere i suoi utenti
   4. **Gestione Utenti**:
      - **Aggiungi Utenti**: Apre un dialog per aggiungere nuovi utenti/gruppi
      - **Rimuovi Selezionati**: Rimuove gli utenti selezionati (selezione multipla con Ctrl/Shift)
      - **Aggiorna Lista**: Ricarica la lista utenti

   ### Tab App

   1. **Carica App**: Recupera tutte le app pubblicate
   2. **Ricerca**: Filtra app per nome
   3. **Visualizza Utenti**: Seleziona un'app per vedere chi ha accesso

   ### Tab Report

   1. **Carica Report**: Recupera tutti i report del tenant
   2. **Ricerca**: Filtra report per nome
   3. **Visualizza Info**: Mostra ID, nome e workspace di appartenenza

   ### Tab Export & Batch

   #### Esportazione Dati

   - **Esporta Workspace**: Esporta lista completa workspace in Excel/CSV
   - **Esporta App**: Esporta lista app
   - **Esporta Report**: Esporta lista report
   - **Esporta Tutto**: Crea un file Excel con sheet multipli contenenti tutti i dati

   #### Operazioni Batch

   1. Vai al tab **Workspace** e seleziona multipli workspace (Ctrl+Click)
   2. Torna al tab **Export & Batch**
   3. Inserisci:
      - Email utente o nome gruppo
      - Ruolo (Admin, Member, Contributor, Viewer)
      - Tipo (User, Group, App)
   4. Clicca **"Aggiungi ai Workspace Selezionati"**
   5. Monitora il progresso nel **Log Operazioni**

   ## Ruoli Disponibili

   - **Admin**: Amministratore completo del workspace
   - **Member**: Può pubblicare contenuti e gestire permessi
   - **Contributor**: Può pubblicare contenuti ma non gestire permessi
   - **Viewer**: Solo visualizzazione

   ## Tipi di Principal

   - **User**: Utente singolo (email)
   - **Group**: Gruppo di Azure AD / Microsoft 365
   - **App**: Service Principal / App Registration

   ## Struttura del Progetto

   ```
   AMS POWERBI/
   │
   ├── auth.py                 # Modulo autenticazione Service Principal
   ├── powerbi_client.py       # Client API Power BI Admin
   ├── gui_app.py              # Interfaccia grafica Tkinter
   │
   ├── requirements.txt       # Dipendenze Python
   ├── .env                   # Configurazione credenziali (NON committare!)
   ├── .env.example           # Template configurazione
   ├── .gitignore             # File da ignorare in Git
   └── README.md              # Questa documentazione
   ```

   ## API Utilizzate

   L'applicativo utilizza le seguenti API Power BI Admin:

   ### Workspace (Groups)
   - `GET /admin/groups` - Lista tutti i workspace
   - `GET /admin/groups/{groupId}/users` - Utenti di un workspace
   - `POST /admin/groups/{groupId}/users` - Aggiungi utente
   - `DELETE /admin/groups/{groupId}/users/{user}` - Rimuovi utente

   ### App
   - `GET /admin/apps` - Lista tutte le app
   - `GET /admin/apps/{appId}/users` - Utenti di un'app

   ### Report
   - `GET /admin/reports` - Lista tutti i report
   - `GET /groups/{groupId}/reports` - Report di un workspace

   ## Troubleshooting

   ### Errore "Autenticazione fallita"

   1. Verifica che le credenziali nel file `.env` siano corrette
   2. Controlla che il Service Principal abbia i permessi necessari
   3. Verifica che l'admin consent sia stato dato alle API permissions

   ### Errore "401 Unauthorized"

   - Il Service Principal non è abilitato nelle impostazioni tenant di Power BI
   - Vai su Power BI Admin Portal > Tenant settings e verifica le impostazioni

   ### Errore "403 Forbidden"

   - Il Service Principal non ha privilegi amministrativi sufficienti
   - Verifica i permessi API e l'appartenenza ai gruppi di sicurezza

   ### L'applicazione non trova workspace/app/report

   - Assicurati di aver cliccato sui pulsanti "Carica Workspace/App/Report"
   - Verifica che il Service Principal abbia accesso tenant-wide

   ### Errore nell'aggiunta utenti

   - Verifica che l'email sia corretta e l'utente esista nel tenant
   - Per i gruppi, usa il nome esatto del gruppo Azure AD
   - Controlla che il workspace supporti il tipo di principal selezionato

   ## Sicurezza

   ### Best Practices

   1. **MAI committare il file `.env`** su repository pubblici
   2. **Ruota regolarmente i Client Secret** (ogni 6-12 mesi)
   3. **Usa il principio del minimo privilegio**: dai solo i permessi strettamente necessari
   4. **Monitora l'uso** del Service Principal tramite Azure AD logs
   5. **Limita l'accesso** al file `.env` solo agli amministratori autorizzati

   ### Logging e Audit

   - Tutte le operazioni API sono tracciate da Azure AD e Power BI
   - Usa il tab "Export & Batch" per tenere un log locale delle operazioni batch
   - Esporta regolarmente gli snapshot degli accessi per audit

   ## Limitazioni

   1. **Rate Limiting**: Le API Power BI hanno limiti di rate. Per tenant molto grandi, considera di aggiungere delay tra le chiamate batch
   2. **Capacità Premium**: Alcune funzionalità richiedono workspace Premium
   3. **Permessi App**: La gestione utenti app potrebbe essere limitata a seconda della configurazione
   4. **Timeout**: Operazioni su migliaia di workspace potrebbero richiedere tempo

   ## Sviluppi Futuri

   Possibili miglioramenti:

   - [ ] Checkbox reali per selezione multipla workspace/app/report
   - [ ] Gestione gruppi di sicurezza Azure AD integrata
   - [ ] Schedulazione operazioni batch
   - [ ] Report di compliance e audit
   - [ ] Integrazione con Azure Key Vault per gestione secret
   - [ ] Supporto Multi-tenant
   - [ ] Dashboard analytics sugli accessi
   - [ ] Notifiche email per operazioni completate
   - [ ] Rollback automatico in caso di errori batch

   ## Supporto

   Per problemi o domande:

   1. Verifica la documentazione ufficiale: https://learn.microsoft.com/en-us/rest/api/power-bi/
   2. Controlla i log di Azure AD per dettagli sugli errori di autenticazione
   3. Usa il log interno dell'applicazione per tracciare le operazioni

   ## Licenza

   Questo progetto è fornito "as-is" senza garanzie. Usalo a tuo rischio.

   ## Crediti

   Sviluppato utilizzando:
   - [MSAL Python](https://github.com/AzureAD/microsoft-authentication-library-for-python) - Autenticazione Microsoft
   - [Requests](https://requests.readthedocs.io/) - HTTP client
   - [Pandas](https://pandas.pydata.org/) - Data manipulation ed export
   - [Tkinter](https://docs.python.org/3/library/tkinter.html) - GUI framework

   ---

**Power BI Access Manager** - Gestione centralizzata e semplificata degli accessi Power BI
#   A M S - P O W E R B I 
 
 