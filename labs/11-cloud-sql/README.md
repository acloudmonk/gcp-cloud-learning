# Module 11 — Query PostgreSQL on Cloud SQL

**Time** 35–50 minutes, including instance creation and deletion

**Goal** Create a Cloud SQL for PostgreSQL instance, connect through the Cloud SQL Auth Proxy, load a synthetic inventory, and run a report from a second database connection.

Cloud SQL manages the PostgreSQL server. The proxy uses Google Cloud credentials to open an encrypted connection to the instance. PostgreSQL still checks the database user and password. This lab keeps the proxy on the Cloud Shell machine’s loopback address and requires connectors at the instance. [Cloud SQL Auth Proxy overview](https://docs.cloud.google.com/sql/docs/postgres/sql-proxy)

## Before you begin

- Complete [Lab 01](../01-cloud-shell/README.md) and review the SQL query in [Lab 04](../04-storage-bigquery/README.md). Use this checkout in Cloud Shell with Bash. Check `psql --version` and `cloud-sql-proxy --version`. If you need the proxy, follow the download instructions for v2 and keep the binary outside the checkout. [Cloud SQL Auth Proxy quickstart](https://docs.cloud.google.com/sql/docs/postgres/connect-instance-auth-proxy) · [psql reference](https://www.postgresql.org/docs/16/app-psql.html)
- Use a dedicated, billing-enabled learning project. Your user needs permission to enable the Cloud SQL Admin API, create and delete instances and databases, set the PostgreSQL password, and connect through the proxy. If you lack those permissions, use a guided lab with a temporary project. [Cloud SQL for PostgreSQL guided lab](https://www.skills.google/focuses/937)
- Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). A running instance, storage, and its public IP can incur charges. Create the instance after checking the client tools and delete it when you finish. [Cloud SQL pricing](https://cloud.google.com/sql/pricing)

## 1. Confirm the project and create the instance

Replace `YOUR_LEARNING_PROJECT_ID`. Confirm the account and project before provisioning. Keep this Cloud Shell tab open for setup, proxy, and cleanup. Run the block once to keep the same instance name if you resume.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
INSTANCE="lab11-postgres-$(date +%s)-${RANDOM}"
DATABASE='inventory_lab'

gcloud auth list --filter=status:ACTIVE --format='value(account)'
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

Create a zonal PostgreSQL 16 instance using the Enterprise edition and a `db-f1-micro` shared-core machine. The instance has a public IP so Cloud Shell can reach it through the proxy. Connector enforcement requires an authorized Cloud SQL connector, and the lab leaves authorized networks empty. Automated backups and deletion protection are disabled for this disposable instance with synthetic data. Resolve any error before proceeding. [Instance creation flags](https://docs.cloud.google.com/sdk/gcloud/reference/sql/instances/create)

```bash
gcloud services enable sqladmin.googleapis.com --project="$PROJECT_ID"
gcloud sql instances create "$INSTANCE" --project="$PROJECT_ID" --region="$REGION" \
  --database-version=POSTGRES_16 --edition=enterprise --tier=db-f1-micro \
  --availability-type=zonal --storage-size=10 --assign-ip \
  --connector-enforcement=REQUIRED --no-backup --no-deletion-protection
```

## 2. Set a database password and start the proxy

Choose a strong password used only for this lab. Enter it in the hidden prompt and keep it in your password manager. Keep it out of command arguments, shell history, notes, and Git. [Set a Cloud SQL password](https://docs.cloud.google.com/sdk/gcloud/reference/sql/users/set-password)

```bash
gcloud sql users set-password postgres --instance="$INSTANCE" --project="$PROJECT_ID" \
  --prompt-for-password
gcloud sql databases create "$DATABASE" --instance="$INSTANCE" --project="$PROJECT_ID"
CONNECTION_NAME="$(gcloud sql instances describe "$INSTANCE" --project="$PROJECT_ID" \
  --format='value(connectionName)')"
```

Authorize Cloud Shell if prompted. Start the proxy on port `5433` and leave it running. If it reports that Application Default Credentials are missing, run `gcloud auth application-default login` with your lab account and retry. For an IAM error, check that the account has Cloud SQL connection permission. If the port is already in use, choose another port and use it in both `psql` commands. [Connect using the Auth Proxy](https://docs.cloud.google.com/sql/docs/postgres/connect-auth-proxy)

```bash
cloud-sql-proxy --address=127.0.0.1 --port=5433 "$CONNECTION_NAME"
```

## 3. Load and query the sample data

Open a second tab in the same Cloud Shell session. From the repository root, run the commands below and enter the database password at each prompt. The `--password` flag requests a prompt. `ON_ERROR_STOP` makes `psql` exit on SQL errors.

```bash
cd labs/11-cloud-sql
psql --host=127.0.0.1 --port=5433 --username=postgres --dbname=inventory_lab \
  --password --no-psqlrc --set=ON_ERROR_STOP=1 --file=setup.sql
psql --host=127.0.0.1 --port=5433 --username=postgres --dbname=inventory_lab \
  --password --no-psqlrc --set=ON_ERROR_STOP=1 --file=report.sql
```

[setup.sql](setup.sql) creates a table with a unique SKU and a nonnegative quantity, then inserts or updates three sample rows. [report.sql](report.sql) reads them in a separate connection and should show **3 item types** and **10 total units**. Rerunning the setup updates the same sample rows.

## 4. Clean up

Stop the proxy with **Ctrl+C** in the first tab. Confirm that `INSTANCE` and `PROJECT_ID` still point to the lab. Deleting the instance removes the lab database. Review the confirmation prompt before continuing.

```bash
gcloud sql instances delete "$INSTANCE" --project="$PROJECT_ID"
```

Verify the instance is gone from **Cloud SQL > Instances** and review project billing. Remove the lab password from your password manager. In your notes, explain how proxy authentication differs from PostgreSQL authentication and how the separate report connection demonstrated persistence. Use placeholders for your project and instance names.
