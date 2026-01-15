# IBM Db2 Warehouse MCP Server

A Model Context Protocol (MCP) server that provides an interface to interact with IBM Db2 Warehouse on Cloud (SaaS) and other Db2 instances. This server allows LLM agents to securely inspect schemas, list tables, retrieve DDL, and execute read-only SQL queries.

## Features

-   **List Schemas**: Retrieve all available schemas in the database.
-   **List Tables**: List tables in the current or a specific schema.
-   **Get Table DDL**: Generate `CREATE TABLE` statements, including Primary Keys and Indexes, by querying system catalog views (`SYSCAT`).
-   **Execute SQL**: Run read-only SQL queries (`SELECT`, `WITH`, `VALUES`).
    *   *Security*: Blocks modification statements like `INSERT`, `UPDATE`, `DELETE`, `DROP`.

## Security

-   **Parameterized Queries**: The `list_tables` and `get_table_ddl` tools differ to `ibm_db` bind parameters to prevent SQL Injection.
-   **Read-Only Enforcement**: The `sql_query` tool strictly validates that queries start with allowed read-only keywords.
-   **SSL Support**: Configured for secure SSL connections by default (required for Db2 SaaS).
-   **IAM Support**: Supports IBM Cloud IAM API Key authentication (`Authentication=GSSPLUGIN`).

## Prerequisites

-   Python 3.10+
-   IBM Db2 Warehouse on Cloud instance (or compatible Db2 database)
-   `ibm_db` driver dependencies (automatically handled by pip on most systems, but may require `libdb2.so` on Linux)

## Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/yourusername/db2-mcp-server.git
    cd db2-mcp-server
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## Configuration

Create a `.env` file in the project root with your Db2 credentials. You can use either a standard User ID/Password or an IAM API Key.

**Option 1: IAM API Key (Recommended for SaaS)**
```ini
DB2_DATABASE=BLUDB
DB2_HOSTNAME=your-hostname.db2w.cloud.ibm.com
DB2_PORT=50001
DB2_PROTOCOL=TCPIP
DB2_SECURITY=SSL
DB2_APIKEY=your_ibm_cloud_api_key
```

**Option 2: User ID & Password**
```ini
DB2_DATABASE=BLUDB
DB2_HOSTNAME=your-hostname.db2w.cloud.ibm.com
DB2_PORT=50001
DB2_PROTOCOL=TCPIP
DB2_SECURITY=SSL
DB2_UID=your_username
DB2_PWD=your_password
```

## Usage

### Running with npx (MCP Inspector)
You can verify the server using the MCP Inspector:

```bash
npx @modelcontextprotocol/inspector \
  /path/to/venv/bin/python \
  server.py
```

### Configuring for MCP Clients (e.g., Claude Desktop, Antigravity)
Add the server configuration to your MCP settings file (e.g., `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "db2-warehouse": {
      "command": "/absolute/path/to/venv/bin/python",
      "args": [
        "/absolute/path/to/server.py"
      ],
      "env": {
        "DB2_APIKEY": "your_api_key_here_or_use_dot_env_file"
      }
    }
  }
}
```
*Note: The server automatically loads variables from the `.env` file in its directory, so you don't strictly need to pass them in the JSON config if the `.env` file is present.*

## License

MIT
