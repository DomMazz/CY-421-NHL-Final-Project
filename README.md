# NHL Player Management API

## CY-421 Cloud Computing — Final Project

- **Developer:** Dominick Mazzella
- **University:** Sacred Heart University
- **Semester:** Fall 2026
- **Project:** Cloud-Native REST API — Production Enhancements

---

## 1. Project Overview

The NHL Player Management API is a cloud-native REST API developed using Python and Microsoft Azure. The application provides authenticated operations for creating, retrieving, updating, deleting, and validating NHL player records.

This final project extends the original midterm REST API into a persistent, secure, automated, and observable cloud application.

Major enhancements include:

- Persistent Azure SQL Database storage
- Database-generated player identifiers
- Azure Key Vault secret management
- Managed identity authentication
- Secure API key authorization
- Automated batch player validation
- Scheduled Azure Logic App execution
- Success and failure email notifications
- Application Insights monitoring
- Custom OpenTelemetry instrumentation
- Correlated application and database telemetry
- Comprehensive 15-tile Azure monitoring dashboard
- Role-based access control and governance

---

## 2. Standout Feature: End-to-End Observability

The primary distinguishing feature of this project is its end-to-end observability and operational monitoring architecture.

Rather than relying exclusively on default Azure monitoring capabilities, the application implements custom Python OpenTelemetry instrumentation to correlate API requests, SQL dependencies, and custom business events.

A shared operation ID allows related telemetry records to be examined together, providing visibility into individual batch validation operations.

The monitoring architecture provides insight into:

- API availability and request activity
- HTTP success and failure rates
- Average and P95 response latency
- Endpoint utilization
- Database resource utilization
- SQL dependency performance
- Unauthorized API requests
- Key Vault activity and client errors
- Automated workflow execution
- Business-level batch validation results

These capabilities are presented through a shared 15-tile Azure monitoring dashboard.

---

## 3. Cloud Architecture

```mermaid
flowchart TD
    Client[API Client] -->|HTTPS and API Key| API[Azure Functions REST API]
    Logic[Azure Logic App] -->|Managed Identity| KV[Azure Key Vault]
    KV -->|API Key Retrieval| Logic
    Logic -->|Authenticated PATCH| API
    API -->|Key Vault Reference| KV
    API -->|Managed Identity and Encrypted SQL| SQL[Azure SQL Database]
    API -->|Requests, Dependencies and Custom Events| AI[Application Insights]
    Logic -->|Success or Failure| Email[Email Notifications]
    AI --> Dashboard[Azure Monitoring Dashboard]
    SQL -->|Resource Metrics| Dashboard
    KV -->|Security Metrics| Dashboard
    Logic -->|Workflow Metrics| Dashboard
    Professor[Instructor] -->|Read-Only Access| Dashboard
```

### Azure Services

| Service | Purpose |
|---|---|
| Azure Functions | Hosts the Python REST API |
| Azure SQL Database | Persistent relational data storage |
| Azure Key Vault | Secure API key storage |
| Azure Managed Identity | Passwordless Azure service authentication |
| Azure Logic Apps | Scheduled batch validation |
| Application Insights | Application telemetry and monitoring |
| Azure Monitor | Resource metrics and operational analytics |
| Azure Dashboard | Centralized monitoring visualization |
| Azure Storage | Function App infrastructure and deployment storage |
| Microsoft Entra ID | Identity and access management |
| Azure RBAC | Least-privilege resource authorization |

The final project resources are deployed in the Azure France Central region.

---

## 4. Technology Stack

- Python 3.14
- Azure Functions Python programming model v2
- Azure Functions Flex Consumption
- Azure SQL Database
- Microsoft ODBC Driver 18 for SQL Server
- pyodbc
- Azure Identity SDK
- Azure Monitor OpenTelemetry
- Kusto Query Language (KQL)
- Azure Logic Apps
- Visual Studio Code
- Thunder Client
- Git and GitHub
- Azure CLI
- Azure Functions Core Tools

---

## 5. Deployed API

### Base URL

https://func-final-nhl-dm-cvdeahakbrapbfet.francecentral-01.azurewebsites.net/api

### Authentication

All API endpoints require a valid API key supplied through the following HTTP request header:

```http
x-api-key: YOUR_API_KEY
```

Requests containing JSON data should also include:

```http
Content-Type: application/json
```

Actual API keys are intentionally excluded from this repository.

Missing or invalid API keys return HTTP 401 Unauthorized.

---

## 6. API Endpoint Reference

| Method | Endpoint | Description | Success Status |
|---|---|---|---|
| GET | /api/players | Retrieve all players | 200 |
| POST | /api/players | Create a player | 201 |
| PUT | /api/players/{id} | Update an existing player | 200 |
| DELETE | /api/players/{id} | Delete an existing player | 200 |
| PATCH | /api/players/validate | Execute batch validation | 200 |

### GET — Retrieve All Players

```http
GET /api/players
```

Returns an array of player records stored in Azure SQL Database.

Example response:

```json
[
  {
    "id": 3,
    "name": "Connor McDavid",
    "team": "Edmonton Oilers",
    "position": "Center",
    "jersey_number": 97,
    "goals": 64,
    "assists": 89,
    "is_elite_scorer": true
  }
]
```

An empty database returns an empty JSON array.

### POST — Create a Player

```http
POST /api/players
```

Example request body:

```json
{
  "name": "Connor McDavid",
  "team": "Edmonton Oilers",
  "position": "Center",
  "jersey_number": 97,
  "goals": 64,
  "assists": 89
}
```

Returns HTTP 201 Created and the newly created player record, including its database-generated identifier.

### PUT — Update a Player

```http
PUT /api/players/{id}
```

Example request body:

```json
{
  "goals": 70,
  "assists": 95
}
```

Updates supplied, permitted player fields while preserving the remaining fields.

Returns the updated player record or HTTP 404 if the player does not exist.

### DELETE — Delete a Player

```http
DELETE /api/players/{id}
```

Deletes the specified player from Azure SQL Database.

Returns a successful deletion response containing the deleted player information, or HTTP 404 if the player does not exist.

### PATCH — Batch Player Validation

```http
PATCH /api/players/validate
```

No request body is required.

Example response:

```json
{
  "updatedCount": 9,
  "timestamp": "2026-12-01T20:44:31Z"
}
```

The response contains the number of records whose classification changed and a UTC completion timestamp.

---

## 7. Input Validation and Error Handling

The API implements server-side validation to protect data integrity.

Validation includes:

- Required player fields for creation
- Nonempty player names, teams, and positions
- Database-compatible string length restrictions
- Nonnegative integer statistics
- Valid player identifiers
- Restricted update fields
- Protected database-generated identifiers
- Protected elite scorer classifications
- JSON-formatted error responses

### HTTP Status Codes

| Status | Meaning |
|---|---|
| 200 | Successful retrieval, update, deletion, or validation |
| 201 | Player successfully created |
| 400 | Invalid request, JSON, player information, or player ID |
| 401 | Missing or invalid API key, or unavailable authentication configuration |
| 404 | Requested player does not exist |
| 500 | Unexpected internal application error |

Example authentication error:

```json
{
  "error": "Unauthorized"
}
```

---

## 8. Persistent Database Design

The application uses Azure SQL Database instead of the original in-memory data structure.

### Database Table: dbo.Players

| Column | SQL Data Type | Purpose |
|---|---|---|
| id | INT IDENTITY | Primary key and unique player identifier |
| name | NVARCHAR(100) | Player name |
| team | NVARCHAR(100) | NHL team |
| position | NVARCHAR(50) | Player position |
| jersey_number | INT | Jersey number |
| goals | INT | Goal total |
| assists | INT | Assist total |
| is_elite_scorer | BIT | Batch validation classification |

The database uses a primary key, required columns, nonnegative numeric constraints, and a default elite scorer classification of false.

Database access is implemented in a separate Python module using parameterized SQL statements.

Additional database capabilities include:

- Database-generated identifiers
- Encrypted SQL connections
- Server certificate verification
- Microsoft Entra token authentication
- Transient connection retry logic
- Transaction commits and rollbacks
- Database connection cleanup
- Custom SQL dependency instrumentation

Persistence was verified by creating a player, restarting the deployed Azure Function App, and retrieving the same player record afterward.

---

## 9. Batch Validation Business Rule

The batch validation endpoint classifies players according to their goal totals.

| Goal Total | Elite Scorer Classification |
|---|---|
| 40 or more | True |
| Fewer than 40 | False |

The classification is persisted in Azure SQL Database.

The validation operation:

1. Evaluates existing player records.
2. Determines the appropriate elite scorer classification.
3. Updates only records whose classification differs from the expected value.
4. Counts the records actually changed.
5. Commits the database transaction.
6. Returns the update count and UTC timestamp.
7. Records a custom Application Insights event when additional telemetry is enabled.

New player records initially receive a false classification. Changes to player statistics are evaluated during the next batch validation execution.

The operation supports classification changes in both directions.

Repeated validation without changes returns an updatedCount of zero.

### Verified Local Batch Validation Scenarios

The following scenarios were verified through local API testing against Azure SQL Database.

| Scenario | Result |
|---|---|
| Empty database validation | 0 records updated |
| Initial validation of 15 sample players | 9 records updated |
| Repeated validation without changes | 0 records updated |
| Player with exactly 40 goals | Elite scorer |
| Player with exactly 39 goals | Not an elite scorer |
| Classification reversal from 40 to 39 goals | 1 record updated |
| Classification restoration from 39 to 40 goals | 1 record updated |
| Missing or invalid API key | HTTP 401 |

---

## 10. Automated Azure Logic App

The Azure Logic App automates batch player validation on a daily schedule.

### Execution Schedule

- Frequency: Daily
- Scheduled time: 9:00 AM
- Time zone: Eastern Time (US and Canada)

### Workflow

1. Recurrence trigger initiates the workflow.
2. Managed identity authenticates to Azure Key Vault.
3. The API key is securely retrieved.
4. An authenticated PATCH request invokes batch validation.
5. A successful HTTP action generates a success email notification.
6. A failed, timed-out, or skipped HTTP action triggers a failure email notification.
7. The failure branch explicitly marks the workflow run as failed.

Secure inputs and outputs are enabled for the secret retrieval and authenticated HTTP actions to protect sensitive information in workflow execution history.

Both successful and controlled failure scenarios were tested, including email delivery and workflow recovery.

---

## 11. Application Insights and OpenTelemetry

Application Insights provides monitoring for the deployed Azure Function App.

The application extends its monitoring capabilities through custom OpenTelemetry instrumentation.

### Request Telemetry

Monitors:

- API endpoint activity
- HTTP response codes
- Request duration
- Successful and unsuccessful HTTP responses

### SQL Dependency Telemetry

Custom SQL dependency spans track:

- Database operation names
- Dependency duration
- Successful operations
- Failed operations
- Related operation identifiers

### Custom Business Events

The application generates the following custom event:

`ValidationTriggered`

Event properties include:

- updatedCount
- timestamp
- goalThreshold
- validationStatus

### End-to-End Correlation

API requests, SQL dependency spans, and custom validation events can be correlated using a shared operation ID.

This correlation was verified using Application Insights Logs and KQL.

### Example KQL Query

```kusto
union
    (requests | extend TelemetryType = "API Request"),
    (dependencies | extend TelemetryType = "SQL Dependency"),
    (customEvents | extend TelemetryType = "Custom Event")
| where timestamp > ago(7d)
| project timestamp, TelemetryType, name, operation_Id
| order by timestamp desc
```

This query provides a combined view of related application telemetry. Filtering by a specific operation ID isolates an individual correlated operation.

---

## 12. Azure Monitoring Dashboard

### Dashboard Name

`FinalProject-DominickMazzella`

The shared Azure monitoring dashboard contains 15 monitoring tiles covering application health, performance, database utilization, security, automation, and business analytics.

| # | Dashboard Tile |
|---|---|
| 1 | API Health - Requests and Failures |
| 2 | API Health - HTTP Success Rate |
| 3 | API Performance - Average and P95 Latency |
| 4 | API Usage - Requests by Endpoint |
| 5 | API Health - HTTP Status Code Distribution |
| 6 | Azure SQL - Database Utilization |
| 7 | Azure SQL - Data Storage Utilization |
| 8 | Azure SQL - Dependency Performance |
| 9 | Key Vault - Security and Access |
| 10 | Security - Unauthorized API Requests |
| 11 | Security - Key Vault Client Errors (4xx) |
| 12 | Logic App - Automation Outcomes |
| 13 | Automation - Logic App Execution Duration |
| 14 | Custom KQL - Batch Validation Statistics |
| 15 | Business Analytics - NHL Batch Validation History |

### Dashboard Configuration

- Monitoring window: Previous seven days
- Automatic refresh: Every five minutes
- Dashboard type: Shared Azure dashboard
- Access: Authorized read-only instructor access

### Dashboard Link

[Open the Final Project Azure Monitoring Dashboard](https://portal.azure.com/#@mail.sacredheart.edu/dashboard/arm/subscriptions/f218b361-5350-42ac-9f56-489c0e01a961/resourcegroups/rg-final-nhl-dm/providers/microsoft.portal/dashboards/finalproject-dominickmazzella)

Azure authentication and appropriate resource permissions are required.

The exported dashboard properties are included in `dashboard-properties.json`.

The dashboard uses a rolling monitoring window. Historical activity may no longer appear after it falls outside that window.

---

## 13. Security and Governance

The application implements multiple security and governance controls.

### Secure Secret Management

- API key stored in Azure Key Vault
- Azure Function App Key Vault reference
- Managed identity secret retrieval
- No hardcoded API keys in application source
- Sensitive configuration excluded from Git
- Secure Logic App inputs and outputs

### Least-Privilege Access

- Managed identities for Azure service authentication
- Restricted database permissions
- Azure RBAC resource authorization
- Read-only instructor dashboard access
- Time-bound instructor monitoring permissions

### Database Security

- Microsoft Entra authentication
- Encrypted SQL connections
- Server certificate verification
- Parameterized SQL queries
- Restricted update fields
- Transaction management

### Operational Governance

- Application request and dependency telemetry
- Custom business event monitoring
- Automated workflow execution history
- UTC validation timestamps
- Centralized operational dashboard
- Version-controlled source and dashboard configuration

### Cost Management

The application uses Azure Functions Flex Consumption, Azure Logic Apps Consumption, and an Azure SQL Database free-offer serverless configuration to help manage academic project costs.

### Production Considerations

Potential future improvements include:

- Automated API key rotation
- More restrictive network access
- API Management and stronger client authentication
- Infrastructure-as-code deployment
- Automated integration testing
- Monitoring alerts and notification rules

---

## 14. Repository Structure

```text
CY-421 Final Project/
├── .funcignore
├── .gitignore
├── dashboard-properties.json
├── database-schema.sql
├── database.py
├── function_app.py
├── host.json
├── local.settings.example.json
├── README.md
├── requirements.txt
├── seed_players.py
└── telemetry.py
```

| File | Purpose |
|---|---|
| function_app.py | REST endpoints, authentication, validation, and responses |
| database.py | Azure SQL connection and database operations |
| database-schema.sql | Azure SQL database schema creation and verification script |
| telemetry.py | Custom monitoring and OpenTelemetry instrumentation |
| seed_players.py | Sample NHL player data initialization |
| host.json | Azure Functions host configuration |
| requirements.txt | Python package dependencies |
| dashboard-properties.json | Exported Azure dashboard properties |
| local.settings.example.json | Safe local configuration template |
| .gitignore | Git exclusions for sensitive and generated files |
| .funcignore | Azure Functions deployment exclusions |
| README.md | Project documentation |

The actual `local.settings.json` file is intentionally excluded from version control.

---

## 15. Local Development Setup

### Prerequisites

- Python 3.14
- Azure Functions Core Tools v4
- Azure CLI
- Microsoft ODBC Driver 18 for SQL Server
- Git
- An authorized Azure account
- Access to a configured Azure SQL Database
- Azurite for local development storage when required

### Step 1 — Obtain the Repository

Clone the repository using its GitHub clone URL and open the project folder.

### Step 2 — Create a Virtual Environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 3 — Install Dependencies

```powershell
pip install -r requirements.txt
```

### Step 4 — Configure Local Settings

For a fresh repository clone, create the local configuration file only if it does not already exist.

```powershell
if (-not (Test-Path local.settings.json)) {
    Copy-Item local.settings.example.json local.settings.json
}
```

Replace the placeholders in the newly created `local.settings.json` file with authorized configuration values.

If a local configuration file already exists, preserve its existing settings and update only the values that require changes.

Do not modify the example configuration or commit the actual configuration file.

### Step 5 — Authenticate to Azure

```powershell
az login
```

The authenticated Azure identity must have the required Azure SQL Database permissions.

The database must also contain the required `dbo.Players` table.

For a newly provisioned database, an authorized database administrator can execute the included `database-schema.sql` script to create the required table and verify its column definitions.

The schema script does not overwrite an existing table or migrate an older database schema.

The application identity requires SELECT, INSERT, UPDATE, and DELETE permissions on `dbo.Players` for normal application operations.

### Step 6 — Start the Function App

Start Azurite if required by the local storage configuration.

```powershell
func start
```

Local API base URL:

```text
http://localhost:7071/api
```

### Step 7 — Optional Sample Data Initialization

With the local Function App running, open a second terminal and execute:

```powershell
python seed_players.py
```

The script inserts 15 sample NHL player records and skips matching existing player names.

The sample player statistics are intended for application testing and are not a live NHL statistics feed.

---

## 16. Environment Configuration

| Setting | Purpose |
|---|---|
| AzureWebJobsStorage | Azure Functions storage configuration |
| FUNCTIONS_WORKER_RUNTIME | Python runtime selection |
| API_KEY | API authentication secret |
| SQL_SERVER | Azure SQL server hostname |
| SQL_DATABASE | Azure SQL database name |
| AZURE_CLIENT_ID | User-assigned managed identity client ID |
| APPLICATIONINSIGHTS_CONNECTION_STRING | Application Insights destination |
| APPLICATIONINSIGHTS_AUTHENTICATION_STRING | Azure Functions monitoring authentication configuration |

The deployed application uses Azure-managed configuration and identity-based authentication.

The API key is resolved through an Azure Key Vault reference.

Cloud-specific identity and monitoring settings are configured in Azure rather than committed as sensitive local configuration.

---

## 17. Azure Deployment

The application is deployed using Azure Functions Core Tools.

```powershell
func azure functionapp publish func-final-nhl-dm
```

Deployment requires an authorized Azure identity and the appropriate preconfigured Azure resources.

The existing deployment includes:

- Azure Function App
- Azure SQL Database and schema
- Azure Key Vault secret
- Managed identities and role assignments
- Application Insights configuration
- Azure Logic App workflow
- Shared Azure monitoring dashboard

### Deployment Artifacts

The repository includes the following supporting deployment artifacts:

- `database-schema.sql` — Database table creation and schema verification script.
- `dashboard-properties.json` — Exported configuration of the shared 15-tile Azure monitoring dashboard.
- `local.settings.example.json` — Safe local configuration template containing placeholder values.

The repository contains the application source, database schema, configuration template, and dashboard properties.

Other Azure resources, managed identities, role assignments, and Logic App workflow settings are configured separately in the Azure environment. Publishing the Function App does not automatically provision these resources.

---

## 18. Testing and Verification

The project was tested locally and in the deployed Azure environment.

| Test Scenario | Result |
|---|---|
| Local CRUD operations | PASS |
| Deployed GET request | PASS |
| Deployed POST request | PASS |
| Deployed PUT request | PASS |
| Deployed DELETE request | PASS |
| Deletion of nonexistent player | PASS |
| Database persistence after Function App restart | PASS |
| Valid API key authentication | PASS |
| Missing API key rejection | PASS |
| Invalid API key rejection | PASS |
| Initial batch validation | PASS |
| Repeated batch validation | PASS |
| Elite scorer boundary conditions | PASS |
| Classification reversal | PASS |
| Logic App successful execution | PASS |
| Logic App controlled failure execution | PASS |
| Success email notification | PASS |
| Failure email notification | PASS |
| Application Insights Live Metrics | PASS |
| HTTP error telemetry | PASS |
| Custom validation event telemetry | PASS |
| SQL dependency telemetry | PASS |
| End-to-end telemetry correlation | PASS |
| Shared 15-tile Azure dashboard | PASS |

Supporting screenshots and detailed testing evidence are maintained in the final project submission documentation.

---

## 19. Project Management

Git and GitHub provide source control, project organization, and version tracking.

Azure DevOps Boards provides project management and work item tracking through an Agile Kanban board.

### Azure DevOps Project

- **Project:** CY-421-NHL-Final-Project
- **Process:** Agile
- **Visibility:** Private
- **Instructor Access:** Readers security group
- **Work Item Board:** [Azure DevOps Kanban Board](https://dev.azure.com/mazzellad/CY-421-NHL-Final-Project/_boards/board/t/CY-421-NHL-Final-Project%20Team/Stories)

### Work Item Tracking

The project contains one Epic, two Features, and 21 User Stories covering cloud infrastructure, database persistence, API authentication, business logic, automation, monitoring, security, testing, documentation, and final delivery.

Completed implementation and testing activities were documented retrospectively. Remaining documentation and submission activities are tracked through final project delivery.

The Kanban board organizes work items into New, Active, Resolved, and Closed states.

Instructor read-only access has been configured through the project Readers security group, following the principle of least privilege.

Project management screenshots and supporting evidence are included in the final project report.

---

## 20. Conclusion

The NHL Player Management API demonstrates the evolution of a basic REST API into a persistent, secure, automated, and observable cloud-native application.

The final implementation integrates Azure SQL Database, Azure Key Vault, managed identities, Azure Logic Apps, Application Insights, and Azure Monitor into a cohesive cloud architecture.

The project's distinguishing achievement is its end-to-end observability architecture, combining custom application instrumentation, correlated telemetry, business-level analytics, and a comprehensive 15-tile monitoring dashboard.

This project demonstrates practical cloud computing principles involving persistence, security, automation, monitoring, governance, and operational visibility.

---

## Author

Dominick Mazzella

Sacred Heart University

CY-421 Cloud Computing — Fall 2026
