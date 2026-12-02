# Module 23 — Compare BigQuery scans with partition pruning

**Time** 25–35 minutes

**Goal** Create a daily partitioned table in BigQuery Sandbox, compare two dry-run estimates, and verify that the table can require a partition filter.

This lab builds on the [BigQuery exercise in Lab 04](../04-storage-bigquery/README.md). A daily partition groups rows by date. When a query filters directly on the partitioning column, BigQuery can skip partitions outside the selected date range. This is called **partition pruning**. [Partitioned tables](https://docs.cloud.google.com/bigquery/docs/partitioned-tables) · [Query partitioned tables](https://docs.cloud.google.com/bigquery/docs/querying-partitioned-tables)

## Before you begin

- Follow the [BigQuery Sandbox setup](https://docs.cloud.google.com/bigquery/docs/sandbox) in a dedicated learning project without linked billing. Confirm the project in BigQuery Studio. You need permission to run query jobs and to create, inspect, update, and delete the lab dataset and table.
- Open the checkout in Cloud Shell with Bash and `bq`. Run from the repository root and keep the same shell through cleanup. The dataset and query jobs use the `US` multi-region. [BigQuery locations](https://docs.cloud.google.com/bigquery/docs/locations)

## 1. Create a dataset and populate a partitioned table

Replace `YOUR_SANDBOX_PROJECT_ID` and run this block once. Confirm the active account and sandbox project. Keep the generated dataset ID and UTC date if you resume.

```bash
PROJECT_ID='YOUR_SANDBOX_PROJECT_ID'
BQ_LOCATION='US'
DATASET="lab23_pruning_$(date +%s)_${RANDOM}"
DATASET_ID="${PROJECT_ID}:${DATASET}"
TABLE_ID="${DATASET_ID}.events"
LAB_DATE="$(date -u +%F)"
LAB_DIR='labs/23-bigquery-partition-pruning'

gcloud auth list --filter=status:ACTIVE --format='value(account)'
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
printf 'Dataset %s, UTC date %s\n' "$DATASET_ID" "$LAB_DATE"
```

If the API is off, enable it with `gcloud services enable bigquery.googleapis.com --project="$PROJECT_ID"`. Then create the dataset and table. The generator produces 1,000 synthetic rows per date over 30 dates ending on `LAB_DATE`. The query saves the results to a table partitioned on `event_date`. [Generator SQL](generate-events.sql) · [Create a partitioned table from query results](https://docs.cloud.google.com/bigquery/docs/creating-partitioned-tables#create_a_partitioned_table_from_a_query_result)

```bash
bq --project_id="$PROJECT_ID" --location="$BQ_LOCATION" mk --dataset "$DATASET_ID" &&
bq --project_id="$PROJECT_ID" --location="$BQ_LOCATION" query --use_legacy_sql=false \
  --parameter="lab_date:DATE:${LAB_DATE}" --destination_table="$TABLE_ID" \
  --time_partitioning_field=event_date --time_partitioning_type=DAY \
  < "$LAB_DIR/generate-events.sql"
```

If dataset creation fails, resolve the error before continuing. Use the next command to verify `numRows` is `30000` and `timePartitioning` specifies `event_date` and `DAY`.

```bash
bq --project_id="$PROJECT_ID" --location="$BQ_LOCATION" --format=prettyjson show "$TABLE_ID"
```

## 2. Compare two dry runs

Both queries add up `units` per date from the same table. The first reads every date. The second filters to one date using the typed parameter you pass to the CLI. A dry run validates the query and estimates bytes processed before execution. [All dates SQL](scan-all-dates.sql) · [One date SQL](scan-one-date.sql) · [Run a dry run](https://docs.cloud.google.com/bigquery/docs/running-queries#dry-run) · [Parameterized queries](https://docs.cloud.google.com/bigquery/docs/parameterized-queries)

```bash
bq --project_id="$PROJECT_ID" --location="$BQ_LOCATION" --dataset_id="$DATASET_ID" \
  query --use_legacy_sql=false --dry_run=true < "$LAB_DIR/scan-all-dates.sql"
bq --project_id="$PROJECT_ID" --location="$BQ_LOCATION" --dataset_id="$DATASET_ID" \
  query --use_legacy_sql=false --dry_run=true --parameter="lab_date:DATE:${LAB_DATE}" \
  < "$LAB_DIR/scan-one-date.sql"
```

Record both byte estimates. Expect the second to be smaller because BigQuery can select a single daily partition before reading the table. Compare the estimated **bytes processed** shown by the dry runs. On-demand billing minimums can affect **bytes billed** for small queries. [BigQuery pricing](https://cloud.google.com/bigquery/pricing)

## 3. Require a partition filter and verify both outcomes

Enable **Require partition filter**. Then repeat the unfiltered dry run. Expect an error that asks for a filter on `event_date` that BigQuery can use for partition elimination. [Require a partition filter](https://docs.cloud.google.com/bigquery/docs/managing-partitioned-tables#require-filter)

```bash
bq --project_id="$PROJECT_ID" --location="$BQ_LOCATION" update \
  --require_partition_filter=true "$TABLE_ID" &&
bq --project_id="$PROJECT_ID" --location="$BQ_LOCATION" --dataset_id="$DATASET_ID" \
  query --use_legacy_sql=false --dry_run=true < "$LAB_DIR/scan-all-dates.sql"
```

Run the filtered query. Expect one row for `LAB_DATE` with `total_units` equal to `3000`. In the BigQuery Studio job history, you can also inspect bytes processed for this execution.

```bash
bq --project_id="$PROJECT_ID" --location="$BQ_LOCATION" --dataset_id="$DATASET_ID" \
  query --use_legacy_sql=false --use_cache=false --parameter="lab_date:DATE:${LAB_DATE}" \
  < "$LAB_DIR/scan-one-date.sql"
```

## 4. Clean up

Confirm that the ID names the lab dataset you created. The recursive command prompts before removing the dataset and its contents.

```bash
printf 'Removing lab dataset %s\n' "$DATASET_ID"
bq --project_id="$PROJECT_ID" --location="$BQ_LOCATION" rm --dataset --recursive "$DATASET_ID"
```

After deletion, `bq --project_id="$PROJECT_ID" show "$DATASET_ID"` should report that the dataset does not exist. In your notes, record both estimates and explain what the filter changed. Use placeholders for resource identifiers.
