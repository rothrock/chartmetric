import csv
import os
import sys

import psycopg2
from psycopg2 import sql as SQL


def load_csv_to_postgres(table_name):
    """
    drop, create, and load a table.
    the program expects two files to exist:

    <table_name>.sql
    <table_name>.csv

    it uses the .sql to create the table.
    next, it loads the .csv into the table

    args:
        table_name: the table to create and load
    """
    sql_filename = f"{table_name}.sql"
    csv_filename = f"{table_name}.csv"

    conn_params = {
        'host': os.environ.get('PG_HOST', 'localhost'),
        'database': os.environ.get('PG_DATABASE', 'postgres'),
        'user': os.environ.get('PG_USER', 'rothrock'),
        'password': os.environ.get('PG_PASSWORD', 'postgres')
    }

    # connect to postgresql
    conn = None
    try:
        conn = psycopg2.connect(**conn_params)
        cur = conn.cursor()

        # create schema if it doesn't exist
        # drop our table if it does exist.
        cur.execute("create schema if not exists chartmetric_jmr")
        cur.execute(f"drop table if exists chartmetric_jmr.{table_name} cascade")
        conn.commit()

        # read and execute create table statement from .sql file
        if not os.path.exists(sql_filename):
            print(f"error: {sql_filename} not found")
            sys.exit(1)

        with open(sql_filename, 'r', encoding='utf-8') as sql_file:
            create_table_sql = sql_file.read()
            cur.execute(create_table_sql)
            conn.commit()
            print(f"executed create table from {sql_filename}")

        # read csv to get column names and data
        if not os.path.exists(csv_filename):
            print(f"error: {csv_filename} not found")
            sys.exit(1)

        with open(csv_filename, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames

            if not fieldnames:
                print(f"error: no columns found in {csv_filename}")
                sys.exit(1)

            insert_query = SQL.SQL("insert into chartmetric_jmr.{} ({}) values ({})").format(
                SQL.Identifier(table_name),
                SQL.SQL(', ').join(map(SQL.Identifier, fieldnames)),
                SQL.SQL(', ').join(SQL.Placeholder() * len(fieldnames))
            )

            row_count = 0
            for row in reader:
                values = [row.get(col, None) or None for col in fieldnames]
                cur.execute(insert_query, values)
                row_count += 1

                if row_count % 1000 == 0:
                    print(f"loaded {row_count} rows...")

            conn.commit()
            print(f"successfully loaded {row_count} rows into chartmetric_jmr.{table_name}")

        cur.close()

    except Exception as e:
        print(f"error: {e}")
        sys.exit(1)
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python load_csv_files.py <table_name>")
        sys.exit(1)

    csv_file = sys.argv[1]
    load_csv_to_postgres(csv_file)


