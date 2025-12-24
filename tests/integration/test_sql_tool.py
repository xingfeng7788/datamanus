import pytest
from src.tools.sql import execute_sql_tool, list_tables_tool, get_schema_tool, DB_PATH
import sqlite3
import os

class TestSqlTool:
    @pytest.fixture(autouse=True)
    def setup_teardown(self):
        # Setup: Create a dummy database
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS test_table (id INTEGER PRIMARY KEY, name TEXT, value INTEGER)")
        cursor.execute("INSERT INTO test_table (name, value) VALUES ('Item 1', 100)")
        cursor.execute("INSERT INTO test_table (name, value) VALUES ('Item 2', 200)")
        conn.commit()
        conn.close()
        
        yield
        
        # Teardown: Remove the database file
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)

    def test_list_tables(self):
        result = list_tables_tool.invoke({})
        assert "test_table" in result

    def test_get_schema(self):
        result = get_schema_tool.invoke({"table_name": "test_table"})
        assert "CREATE TABLE test_table" in result
        assert "id INTEGER PRIMARY KEY" in result

    def test_execute_sql_select(self):
        result = execute_sql_tool.invoke({"query": "SELECT * FROM test_table"})
        assert "Item 1" in result
        assert "100" in result
        assert "Item 2" in result

    def test_execute_sql_insert(self):
        execute_sql_tool.invoke({"query": "INSERT INTO test_table (name, value) VALUES ('Item 3', 300)"})
        result = execute_sql_tool.invoke({"query": "SELECT * FROM test_table WHERE name='Item 3'"})
        assert "Item 3" in result
        assert "300" in result
