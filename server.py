import os
import ibm_db
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv

# Load environment variables
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path=env_path)

# Initialize FastMCP
mcp = FastMCP("Db2 Warehouse MCP Server")

def get_db_connection():
    """Establishes a connection to the Db2 database."""
    base_dsn = (
        f"DATABASE={os.getenv('DB2_DATABASE')};"
        f"HOSTNAME={os.getenv('DB2_HOSTNAME')};"
        f"PORT={os.getenv('DB2_PORT', '50000')};"
        f"PROTOCOL={os.getenv('DB2_PROTOCOL', 'TCPIP')};"
    )
    
    # Check for API Key (IAM Auth)
    api_key = os.getenv('DB2_APIKEY')
    if api_key:
        dsn = base_dsn + f"Authentication=GSSPLUGIN;SECURITY=SSL;ApiKey={api_key};"
    else:
        # Fallback to User/Password
        dsn = base_dsn + (
            f"UID={os.getenv('DB2_UID')};"
            f"PWD={os.getenv('DB2_PWD')};"
            f"SECURITY={os.getenv('DB2_SECURITY', 'SSL')};"
        )
    
    ssl_cert = os.getenv('DB2_SSL_SERVER_CERTIFICATE')
    if ssl_cert:
        dsn += f"SSLServerCertificate={ssl_cert};"
    
    try:
        conn = ibm_db.connect(dsn, "", "")
        return conn
    except Exception as e:
        raise RuntimeError(f"Failed to connect to Db2: {e}")

@mcp.tool()
def list_schemas() -> str:
    """Lists all schemas in the database."""
    conn = get_db_connection()
    try:
        sql = "SELECT SCHEMANAME FROM SYSCAT.SCHEMATA"
        stmt = ibm_db.exec_immediate(conn, sql)
        
        schemas = []
        result = ibm_db.fetch_assoc(stmt)
        while result:
            schemas.append(result['SCHEMANAME'].strip())
            result = ibm_db.fetch_assoc(stmt)
            
        return "\n".join(schemas) if schemas else "No schemas found."
    except Exception as e:
        return f"Error listing schemas: {str(e)}"
    finally:
        ibm_db.close(conn)

@mcp.tool()
def list_tables(schema: str = None) -> str:
    """
    Lists tables in the database.
    
    Args:
        schema: Optional schema name to filter tables. If not provided, lists tables in current schema.
    """
    conn = get_db_connection()
    try:
        if schema:
            sql = "SELECT TABNAME FROM SYSCAT.TABLES WHERE TYPE='T' AND TABSCHEMA = ?"
            stmt = ibm_db.prepare(conn, sql)
            ibm_db.bind_param(stmt, 1, schema.upper(), ibm_db.SQL_PARAM_INPUT, ibm_db.SQL_VARCHAR)
            ibm_db.execute(stmt)
        else:
            sql = "SELECT TABNAME FROM SYSCAT.TABLES WHERE TYPE='T' AND TABSCHEMA = CURRENT SCHEMA"
            stmt = ibm_db.exec_immediate(conn, sql)
        
        tables = []
        result = ibm_db.fetch_assoc(stmt)
        while result:
            tables.append(result['TABNAME'])
            result = ibm_db.fetch_assoc(stmt)
            
        return "\n".join(tables) if tables else f"No tables found{' in schema ' + schema if schema else ''}."
    except Exception as e:
        return f"Error listing tables: {str(e)}"
    finally:
        ibm_db.close(conn)

@mcp.tool()
def sql_query(query: str) -> str:
    """
    Executes a SQL query.
    
    Args:
        query: The SQL query to execute.
    """
    # Simple validation for read-only statements
    query_upper = query.strip().upper()
    if not (query_upper.startswith("SELECT") or query_upper.startswith("WITH") or query_upper.startswith("VALUES")):
        return "Error: Only read-only queries (SELECT, WITH, VALUES) are allowed."

    conn = get_db_connection()
    try:
        stmt = ibm_db.exec_immediate(conn, query)
        
        # Check if query returns results
        try:
            result = ibm_db.fetch_assoc(stmt)
        except:
             return "Query executed successfully."

        results = []
        while result:
            # Convert values to string for display
            row_str = {k: str(v) for k, v in result.items()}
            results.append(str(row_str))
            result = ibm_db.fetch_assoc(stmt)
            
        return "\n".join(results) if results else "Query executed successfully. No results returned."
    except Exception as e:
        return f"Error executing query: {str(e)}"
    finally:
        ibm_db.close(conn)

@mcp.tool()
def get_table_ddl(schema: str, table: str) -> str:
    """
    Generates the CREATE TABLE DDL for a specific table, including primary keys and indexes.
    
    Args:
        schema: The schema name.
        table: The table name.
    """
    conn = get_db_connection()
    schema_upper = schema.upper()
    table_upper = table.upper()
    ddl_parts = []
    
    try:
        # 1. Main Table Definition ==================================================
        sql_cols = """
        SELECT COLNAME, TYPENAME, LENGTH, SCALE, NULLS 
        FROM SYSCAT.COLUMNS 
        WHERE TABSCHEMA = ? AND TABNAME = ? 
        ORDER BY COLNO
        """
        stmt_cols = ibm_db.prepare(conn, sql_cols)
        ibm_db.bind_param(stmt_cols, 1, schema_upper, ibm_db.SQL_PARAM_INPUT, ibm_db.SQL_VARCHAR)
        ibm_db.bind_param(stmt_cols, 2, table_upper, ibm_db.SQL_PARAM_INPUT, ibm_db.SQL_VARCHAR)
        ibm_db.execute(stmt_cols)
        
        columns = []
        result_cols = ibm_db.fetch_assoc(stmt_cols)
        while result_cols:
            col_def = f"  {result_cols['COLNAME']} {result_cols['TYPENAME']}"
            if result_cols['TYPENAME'] in ['VARCHAR', 'CHAR', 'DECIMAL', 'GRAPHIC', 'VARGRAPHIC']:
                 if result_cols['TYPENAME'] == 'DECIMAL':
                     col_def += f"({result_cols['LENGTH']}, {result_cols['SCALE']})"
                 else:
                     col_def += f"({result_cols['LENGTH']})"
            
            if result_cols['NULLS'] == 'N':
                col_def += " NOT NULL"
            columns.append(col_def)
            result_cols = ibm_db.fetch_assoc(stmt_cols)
            
        if not columns:
             return f"Table {schema}.{table} not found or has no columns."

        table_ddl = f"CREATE TABLE {schema_upper}.{table_upper} (\n" + ",\n".join(columns) + "\n);"
        ddl_parts.append(table_ddl)

        # 2. Primary Keys ============================================================
        sql_pk = """
        SELECT K.COLNAME 
        FROM SYSCAT.TABCONST T
        JOIN SYSCAT.KEYCOLUSE K ON T.CONSTNAME = K.CONSTNAME AND T.TABSCHEMA = K.TABSCHEMA AND T.TABNAME = K.TABNAME
        WHERE T.TABSCHEMA = ? AND T.TABNAME = ? AND T.TYPE = 'P'
        ORDER BY K.COLSEQ
        """
        stmt_pk = ibm_db.prepare(conn, sql_pk)
        ibm_db.bind_param(stmt_pk, 1, schema_upper, ibm_db.SQL_PARAM_INPUT, ibm_db.SQL_VARCHAR)
        ibm_db.bind_param(stmt_pk, 2, table_upper, ibm_db.SQL_PARAM_INPUT, ibm_db.SQL_VARCHAR)
        ibm_db.execute(stmt_pk)
        
        pk_cols = []
        result_pk = ibm_db.fetch_assoc(stmt_pk)
        while result_pk:
            pk_cols.append(result_pk['COLNAME'])
            result_pk = ibm_db.fetch_assoc(stmt_pk)
            
        if pk_cols:
            pk_ddl = f"ALTER TABLE {schema_upper}.{table_upper} ADD PRIMARY KEY ({', '.join(pk_cols)});"
            ddl_parts.append(pk_ddl)

        # 3. Indexes (Excluding PK index usually handled by PK constraint, but let's list all user indexes) ==
        # Note: SYSCAT.INDEXES includes system indexes. We try to filter for user-defined or important ones.
        sql_idx = """
        SELECT INDNAME, UNIQUERULE, COLNAMES 
        FROM SYSCAT.INDEXES 
        WHERE TABSCHEMA = ? AND TABNAME = ? 
        AND OWNERTYPE = 'U' -- Filter for user indexes if possible (implied by schema usually)
        """
        stmt_idx = ibm_db.prepare(conn, sql_idx)
        ibm_db.bind_param(stmt_idx, 1, schema_upper, ibm_db.SQL_PARAM_INPUT, ibm_db.SQL_VARCHAR)
        ibm_db.bind_param(stmt_idx, 2, table_upper, ibm_db.SQL_PARAM_INPUT, ibm_db.SQL_VARCHAR)
        ibm_db.execute(stmt_idx)
        
        result_idx = ibm_db.fetch_assoc(stmt_idx)
        while result_idx:
            # COLNAMES usually comes as "+COL1+COL2", need to parse if valid string, else might be raw.
            # Usually formatted like "+COLNAME" or "-COLNAME" (desc). 
            # For simplicity, we just dump the raw colnames string or try to format.
            # Actually extracting correct column list from COLNAMES string is complex.
            # A simpler way is just noting the index exists.
            
            unique_str = "UNIQUE " if result_idx['UNIQUERULE'] == 'U' else ""
            idx_name = result_idx['INDNAME']
            # We will use a simplified representation since parsing "+Col" is tricky without regex.
            # But let's try a basic cleanup: remove + and - 
            raw_cols = result_idx['COLNAMES']
            clean_cols = raw_cols.replace('+', ',').replace('-', ',')[1:] # naive cleanup
            
            idx_ddl = f"CREATE {unique_str}INDEX {schema_upper}.{idx_name} ON {schema_upper}.{table_upper} ({clean_cols}); -- (Note: Col sort order approximate)"
            ddl_parts.append(idx_ddl)
            result_idx = ibm_db.fetch_assoc(stmt_idx)
        
        return "\n\n".join(ddl_parts)
        
    except Exception as e:
        return f"Error retrieving DDL: {str(e)}"
    finally:
        ibm_db.close(conn)

if __name__ == "__main__":
    mcp.run()
