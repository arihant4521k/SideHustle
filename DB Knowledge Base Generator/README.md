# MySQL Database Knowledge Base Generator

A Python utility that automatically scans databases on a MySQL/MariaDB server and generates a structured Markdown knowledge base containing database schemas, tables, columns, indexes, keys, relationships, views, date ranges, and sample records.

The generated documentation makes it easier to understand an existing database, explore its structure, identify potential table relationships, and write SQL queries without repeatedly inspecting the database manually.

## Features

- **Automatic database discovery:** Scans all accessible databases on the server.
- **Schema documentation:** Documents tables, columns, data types, primary keys, indexes, and foreign keys.
- **Potential join-key detection:** Identifies columns with matching names across tables to suggest possible relationships, including in databases without foreign keys.
- **Sample data extraction:** Includes sample records in JSON Lines format to help understand actual data structures.
- **View documentation:** Includes database views and their definitions.
- **Date range detection:** Reports the earliest and latest dates found in indexed date columns.
- **Sensitive data masking:** Automatically masks personal information in sample records.
- **Large-table support:** Uses different sampling strategies to avoid unnecessarily expensive queries.
- **Flexible output:** Generates separate Markdown files for each database or a single consolidated file.
- **Error handling:** Skips tables that fail inspection and records the error instead of stopping the entire process.
- **Read-only operation:** Uses a read-only session and executes only `SELECT` and `SHOW` queries.

## Requirements

- Python 3
- MySQL or MariaDB server access
- Database credentials with sufficient privileges to inspect the databases and read sample records
- PyMySQL

## Installation

Clone the repository or download the project files.

Install the required dependency:

```bash
pip install pymysql
```

## Usage

Run the script:

```bash
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER
```

The script will prompt you for the MySQL password.

Alternatively, set the `MYSQL_PWD` environment variable before running it.

**Linux / macOS:**

```bash
export MYSQL_PWD="YOUR_PASSWORD"
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER
```

**Windows PowerShell:**

```powershell
$env:MYSQL_PWD="YOUR_PASSWORD"
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER
```

For servers that require an encrypted connection, use:

```bash
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER --ssl
```

## Output Structure

By default, the script generates a `db_knowledge_base/` directory.

```text
db_knowledge_base/
│
├── README.md
│
├── database_1.md
├── database_2.md
├── database_3.md
│
└── ...
```

### Generated README.md

The main README acts as an index of the discovered databases and tables. It includes:

- Available databases
- Tables within each database
- Estimated row counts
- Possible join keys between tables

### Database Documentation

Each database gets its own Markdown file containing detailed information about its tables and views.

The documentation includes:

| Information | Description |
|---|---|
| Table names | Names of discovered tables |
| Columns | Column names and data types |
| Primary keys | Primary key definitions |
| Indexes | Available database indexes |
| Foreign keys | Defined table relationships |
| Example values | Representative column values |
| Sample records | Sample rows represented as JSON Lines |
| Date ranges | Earliest and latest dates in indexed date columns |
| Views | View definitions and metadata |

## Sample Rows and Sampling Strategy

The script extracts sample records to provide context about the actual data stored in each table.

The default sample size is **10 rows per table**.

You can increase it using:

```bash
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER --rows 20
```

The sampling strategy depends on the table size and available keys:

| Table condition | Sampling strategy |
|---|---|
| Up to approximately 50,000 rows | Random row sampling |
| Larger tables with a single-column key | Random points within the key range |
| Tables without a usable key | Falls back to the first available rows |

The generated documentation identifies the sampling method used for each table.

For larger tables, key-range sampling helps avoid expensive full-table random sorting.

## Data Privacy and Security

Protecting sensitive information is a core feature of this project.

**Personal data masking is enabled by default.**

The script applies masking rules to sample data:

| Data type | Masking behavior |
|---|---|
| Phone numbers | Preserves the first and last two digits |
| Names | Preserves only the first letter of each word |
| Addresses | Preserves only the first letter of each word |
| Emails | Masks email addresses |
| Free-text content | Hides embedded email addresses and phone numbers |
| JSON values | Preserves field names while replacing values that look like names or links with `<str>` |

### Disabling Masking

To disable masking:

```bash
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER --no-mask
```

**Security warning:** Disabling masking may expose personally identifiable information in the generated Markdown files. Keep these files private and do not upload or share them publicly.

### Read-Only Execution

The script is designed to operate without modifying the database.

- Establishes a read-only session.
- Executes only `SELECT` and `SHOW` queries.
- Does not intentionally insert, update, or delete records.
- Applies a default query timeout of 30 seconds.
- Skips failing tables rather than terminating the entire scan.

Always use credentials with the minimum privileges necessary.

## Configuration Options

The script supports the following command-line options:

| Option | Description |
|---|---|
| `--host` | MySQL server hostname or IP address |
| `--user` | MySQL username |
| `--ssl` | Enables SSL for the database connection |
| `--single-file` | Generates one consolidated Markdown file |
| `--rows N` | Sets the number of sample rows per table |
| `--timeout N` | Sets the query timeout in seconds |
| `--no-mask` | Disables sensitive data masking |
| `--exact-counts` | Performs exact row counts instead of relying on estimates |
| `--only-db` | Scans only the specified database |
| `--exclude-db` | Excludes the specified database |
| `--exclude-table` | Excludes tables matching the specified pattern |

### Useful Examples

**1. Generate a single Markdown file**

```bash
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER --single-file
```

**2. Extract 20 sample rows per table**

```bash
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER --rows 20
```

**3. Scan only a specific database**

```bash
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER --only-db Zapcash_main
```

**4. Exclude a database**

```bash
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER --exclude-db test_database
```

**5. Exclude temporary tables**

```bash
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER --exclude-table "tmp_*"
```

**6. Calculate exact row counts**

```bash
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER --exact-counts
```

**7. Increase query timeout**

```bash
python db_knowledge_base.py --host YOUR_HOST --user YOUR_USER --timeout 60
```

You can combine supported options in a single command.

## Performance Considerations

- Estimated row counts are used by default and may differ slightly from actual counts.
- `--exact-counts` performs full table counts and can be slow on large databases.
- Large tables use key-range sampling when a suitable single-column key is available.
- Tables without usable keys may require scanning initial rows.
- Every query has a configurable timeout, defaulting to 30 seconds.
- The first full scan should preferably be performed outside peak database usage hours.

For large production databases, consider starting with a limited scan using `--only-db` and excluding temporary tables.

## Testing

The script was tested end-to-end using a locally installed MariaDB server.

The test database included:

- Tables with hexadecimal string primary keys.
- A table containing approximately 120,000 records.
- A database view.
- Foreign key relationships.
- Fake customer information.
- Additional indexes to exercise join-key detection.

The following scenarios were also tested:

- Default folder-based output.
- Single-file Markdown output.
- Personal data masking.
- Disabling masking.
- JSON sample handling.
- View and foreign key documentation.
- Table exclusions.
- Incorrect database passwords.
- Large-table sampling.

**Testing limitations:**

- The script has not been tested against the user's actual production database.
- MySQL 8 end-to-end compatibility has not been verified.

## Limitations

- Possible join keys are inferred from shared column names. They are suggestions, not guaranteed relationships.
- Row counts are estimates unless `--exact-counts` is enabled.
- Random sampling on large tables depends on the availability of a suitable single-column key.
- Tables without usable keys use a fallback sampling strategy and may not have representative random samples.
- Masking uses heuristic rules; it should not be treated as a guarantee that all sensitive information has been removed.

## Use Cases

This tool can be useful for:

- Understanding unfamiliar or legacy databases.
- Generating database documentation automatically.
- Exploring large database schemas.
- Identifying potential joins between tables.
- Preparing SQL queries for analytics and reporting.
- Providing structured database context to AI coding assistants and LLMs.
- Creating a searchable Markdown knowledge base for developers.

## Project Structure

```text
project/
│
├── db_knowledge_base.py
└── README.md
```

## License

Choose and add an appropriate open-source license before publishing this project publicly.

---

**Built with Python and PyMySQL.**

Turn your existing MySQL database into a structured, privacy-conscious Markdown knowledge base.