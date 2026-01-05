import os
import json
import hashlib
import xml.etree.ElementTree as ET
from collections import defaultdict
import psycopg2
import uuid

# === Configure your folders ===
xml_input_folder = r"C:\Users\Leo Courant\Desktop\AI_software\genAI\data_folder"
structure_map_file = r"C:\Users\Leo Courant\Desktop\AI_software\genAI\structure_map.json"

# === Configure your PostgreSQL connection ===
PG_CONN_PARAMS = {
    "host": "localhost",
    "port": 5432,
    "database": "leodb",
    "user": "leo",
    "password": "password",
}

# === Function to drop all tables in the connected database schema ===
def drop_all_tables():
    conn = psycopg2.connect(**PG_CONN_PARAMS)
    cursor = conn.cursor()
    try:
        # Fetch all table names in public schema
        cursor.execute("""
            SELECT tablename FROM pg_tables
            WHERE schemaname = 'public';
        """)
        tables = cursor.fetchall()
        for (table_name,) in tables:
            drop_sql = f'DROP TABLE IF EXISTS "{table_name}" CASCADE;'
            print(f"Dropping table: {table_name}")
            cursor.execute(drop_sql)
        conn.commit()
        print("✅ All tables dropped successfully.")
    except Exception as e:
        conn.rollback()
        print(f"❌ Failed to drop tables: {e}")
    finally:
        cursor.close()
        conn.close()

# === Structure hashing utils ===
def get_structure_signature(element):
    child_signatures = {}
    for child in element:
        sig = get_structure_signature(child)
        if child.tag not in child_signatures:
            child_signatures[child.tag] = sig  # collapse repeated tags

    return (
        element.tag,
        tuple(sorted(element.attrib.keys())),
        tuple(sorted(child_signatures.values()))
    )

def hash_structure(signature):
    sig_json = json.dumps(signature, sort_keys=True)
    return hashlib.sha256(sig_json.encode("utf-8")).hexdigest()

def get_xml_structure_hash(file_path):
    root = ET.parse(file_path).getroot()
    signature = get_structure_signature(root)
    return hash_structure(signature), signature, root

# === Load known structure hashes ===
def load_known_structures(map_file):
    if not os.path.exists(map_file):
        return {}
    with open(map_file, "r") as f:
        structure_map = json.load(f)
    return structure_map

# === XML-to-DB schema generation ===
def generate_table_schemas(root):
    tables = {}
    relationships = set()
    element_counts = defaultdict(int)
    prefix = root.tag.lower()

    def get_table_name(tag):
        tag = tag.lower()
        return tag if prefix == tag else f"{prefix}_{tag}"

    def traverse(element, parent_table=None):
        table_name = get_table_name(element.tag)
        if table_name not in tables:
            tables[table_name] = [("id", "TEXT PRIMARY KEY")]

        tag_counter = defaultdict(int)
        for child in element:
            tag_counter[child.tag] += 1

        for child in element:
            column_name = child.tag.lower()
            column_type = "TEXT"
            is_complex = bool(list(child))
            is_repeating = tag_counter[child.tag] > 1

            child_table = get_table_name(child.tag)

            if is_complex or is_repeating:
                if is_repeating:
                    if child_table not in tables:
                        tables[child_table] = [
                            ("id", "TEXT PRIMARY KEY"),
                            ("idx", "INTEGER"),
                        ]
                    fk_column = f"{table_name}_id"
                    if (fk_column, "TEXT") not in tables[child_table]:
                        tables[child_table].append((fk_column, "TEXT"))
                    relationships.add((table_name, "id", child_table, fk_column))
                    if not is_complex:
                        if (column_name, column_type) not in tables[child_table]:
                            tables[child_table].append((column_name, column_type))
                    if is_complex:
                        traverse(child, child_table)
                else:
                    traverse(child, table_name)
                    fk_column = f"{table_name}_id"
                    if (fk_column, "TEXT") not in tables[child_table]:
                        tables[child_table].append((fk_column, "TEXT"))
                    relationships.add((table_name, "id", child_table, fk_column))
            else:
                if (column_name, column_type) not in tables[table_name]:
                    tables[table_name].append((column_name, column_type))

        if parent_table:
            fk_column = f"{parent_table}_id"
            if (fk_column, "TEXT") not in tables[table_name]:
                tables[table_name].append((fk_column, "TEXT"))
            relationships.add((parent_table, "id", table_name, fk_column))

    traverse(root)
    return tables, relationships

# === Apply schema to PostgreSQL ===
def apply_schema_to_db(tables, relationships):
    conn = psycopg2.connect(**PG_CONN_PARAMS)
    cursor = conn.cursor()
    try:
        # Create tables
        for table_name, columns in tables.items():
            columns_sql = ', '.join(f"{col} {col_type}" for col, col_type in columns)
            create_sql = f"CREATE TABLE IF NOT EXISTS {table_name} ({columns_sql});"
            print(f"Executing:\n{create_sql}\n")
            cursor.execute(create_sql)

        # Commit after creating all tables so they are visible for FK constraints
        conn.commit()

        # Add relationships (foreign keys)
        for parent_table, parent_col, child_table, child_col in relationships:
            constraint_name = f"fk_{child_table}_{child_col}"
            fk_sql = f"""
ALTER TABLE {child_table}
ADD CONSTRAINT {constraint_name}
FOREIGN KEY ({child_col})
REFERENCES {parent_table}({parent_col})
ON DELETE CASCADE
ON UPDATE CASCADE;
"""
            try:
                print(f"Executing:\n{fk_sql.strip()}\n")
                cursor.execute(fk_sql)
            except psycopg2.errors.DuplicateObject:
                print(f"Foreign key constraint {constraint_name} already exists, skipping.")
                conn.rollback()
            except psycopg2.errors.UndefinedTable as e:
                print(f"❌ Failed to add FK {constraint_name}: {e}")
                conn.rollback()
            else:
                conn.commit()

        print("✅ Database schema applied successfully.")
    except Exception as e:
        conn.rollback()
        print(f"❌ Failed to apply schema: {e}")
    finally:
        cursor.close()
        conn.close()

# === Save new structure signature and apply schema ===
def save_new_structure(signature_hash, signature, original_filename, map_file, root):
    if os.path.exists(map_file):
        with open(map_file, "r") as f:
            structure_map = json.load(f)
    else:
        structure_map = {}

    existing_numbers = [
        int(fname.replace("file_type_", "").replace(".sig", ""))
        for fname in structure_map.keys()
        if fname.startswith("file_type_")
    ]
    next_number = max(existing_numbers, default=0) + 1
    type_name = f"file_type_{next_number}"
    sig_filename = f"{type_name}.sig"

    # Save .sig file in the same directory as structure_map_file
    sig_path = os.path.join(os.path.dirname(map_file), sig_filename)
    with open(sig_path, "w") as f:
        json.dump({
            "hash": signature_hash,
            "origin_file": original_filename,
            "signature": signature
        }, f, indent=2)

    structure_map[sig_filename] = original_filename
    with open(map_file, "w") as f:
        json.dump(structure_map, f, indent=2)

    print(f"📁 New structure saved: {sig_filename} (from {original_filename})")

    print(f"🔧 Generating and applying DB schema for {original_filename}...")
    tables, relationships = generate_table_schemas(root)
    apply_schema_to_db(tables, relationships)


def insert_xml_data(conn, element, tables, prefix, parent_table=None, parent_id=None, idx=None):
    """
    Recursively insert XML data into the generated tables.
    """
    def get_table_name(tag):
        tag = tag.lower()
        return tag if prefix == tag else f"{prefix}_{tag}"

    table_name = get_table_name(element.tag)
    row_id = str(uuid.uuid4())
    columns = {"id": row_id}
    if parent_table and parent_id:
        columns[f"{parent_table}_id"] = parent_id
    if idx is not None:
        columns["idx"] = idx

    tag_counter = defaultdict(int)
    for child in element:
        tag_counter[child.tag] += 1

    # First, handle simple (non-repeating, non-complex) children as columns
    for child in element:
        column_name = child.tag.lower()
        is_complex = bool(list(child))
        is_repeating = tag_counter[child.tag] > 1
        if not is_complex and not is_repeating:
            columns[column_name] = child.text.strip() if child.text else None

    # Insert the row
    col_names = ', '.join(columns.keys())
    placeholders = ', '.join(['%s'] * len(columns))
    values = list(columns.values())
    with conn.cursor() as cursor:
        insert_sql = f'INSERT INTO {table_name} ({col_names}) VALUES ({placeholders});'
        cursor.execute(insert_sql, values)

    # Now handle complex and/or repeating children
    child_indices = defaultdict(int)
    for child in element:
        is_complex = bool(list(child))
        is_repeating = tag_counter[child.tag] > 1
        child_idx = None
        if is_repeating:
            child_indices[child.tag] += 1
            child_idx = child_indices[child.tag]
        if is_repeating and not is_complex:
            # Insert value in the array table
            array_table_name = get_table_name(child.tag)
            array_row_id = str(uuid.uuid4())
            array_columns = {
                "id": array_row_id,
                f"{table_name}_id": row_id,
                "idx": child_idx,
                child.tag.lower(): child.text.strip() if child.text else None
            }
            col_names = ', '.join(array_columns.keys())
            placeholders = ', '.join(['%s'] * len(array_columns))
            values = list(array_columns.values())
            with conn.cursor() as cursor:
                insert_sql = f'INSERT INTO {array_table_name} ({col_names}) VALUES ({placeholders});'
                cursor.execute(insert_sql, values)
        elif is_complex or (is_repeating and is_complex):
            insert_xml_data(conn, child, tables, prefix, table_name, row_id, child_idx)


# === Main processing loop ===
def process_xml_files(input_folder, map_file):
    # Drop all tables ONCE at the start
    drop_all_tables()

    known_structures = load_known_structures(map_file)
    known_hashes = set()

    # Load all known hashes from .sig files
    for sig_filename in known_structures.keys():
        sig_path = os.path.join(os.path.dirname(map_file), sig_filename)
        if os.path.exists(sig_path):
            with open(sig_path, "r") as f:
                data = json.load(f)
                known_hashes.add(data["hash"])

    for filename in os.listdir(input_folder):
        if not filename.lower().endswith(".xml"):
            continue

        file_path = os.path.join(input_folder, filename)
        try:
            structure_hash, signature, root = get_xml_structure_hash(file_path)
        except Exception as e:
            print(f"⚠️ Skipped invalid XML: {filename} ({e})")
            continue

        tables, relationships = generate_table_schemas(root)
        apply_schema_to_db(tables, relationships)

        # Insert XML data
        prefix = root.tag.lower()
        print(f"⬇️ Inserting data for: {filename}")
        conn = psycopg2.connect(**PG_CONN_PARAMS)
        try:
            insert_xml_data(conn, root, tables, prefix)
            conn.commit()
            print(f"✅ Data inserted for: {filename}")
        except Exception as e:
            conn.rollback()
            print(f"❌ Failed to insert data for {filename}: {e}")
        finally:
            conn.close()
    # Drop all tables ONCE at the start

    known_structures = load_known_structures(map_file)
    known_hashes = set()

    # Load all known hashes from .sig files
    for sig_filename in known_structures.keys():
        sig_path = os.path.join(os.path.dirname(map_file), sig_filename)
        if os.path.exists(sig_path):
            with open(sig_path, "r") as f:
                data = json.load(f)
                known_hashes.add(data["hash"])

    for filename in os.listdir(input_folder):
        if not filename.lower().endswith(".xml"):
            continue

        file_path = os.path.join(input_folder, filename)
        try:
            structure_hash, signature, root = get_xml_structure_hash(file_path)
        except Exception as e:
            print(f"⚠️ Skipped invalid XML: {filename} ({e})")
            continue

        if structure_hash in known_hashes:
            print(f"✅ Structure match found for: {filename}")
            tables, relationships = generate_table_schemas(root)
            apply_schema_to_db(tables, relationships)
        else:
            print(f"➕ New structure found. Storing and generating schema for: {filename}")
            save_new_structure(structure_hash, signature, filename, map_file, root)

# === Run the tool ===
if __name__ == "__main__":
    drop_all_tables()
    process_xml_files(xml_input_folder, structure_map_file)
    print("✅ Processing completed.")