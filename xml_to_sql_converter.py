import xml.etree.ElementTree as ET
import os
from collections import defaultdict

xml_file = r"data_folder\recipe_collection_1.xml"

def parse_xml(file_path):
    tree = ET.parse(file_path)
    root = tree.getroot()
    return root

def generate_table_schemas(root):
    tables = {}
    relationships = set()
    element_counts = defaultdict(int)

    def traverse(element, parent_table=None):
        table_name = element.tag
        if table_name not in tables:
            tables[table_name] = [("ID", "TEXT")]

        # Count occurrences of child tags
        tag_counter = defaultdict(int)
        for child in element:
            tag_counter[child.tag] += 1

        for child in element:
            column_name = child.tag
            column_type = "TEXT"
            is_complex = bool(list(child))

            if is_complex:
                # Complex element → make new table
                traverse(child, table_name)
                fk_column = f"{table_name}_ID"
                if (fk_column, column_type) not in tables[child.tag]:
                    tables[child.tag].append((fk_column, column_type))
                relationships.add((table_name, "ID", child.tag, fk_column))
            else:
                # Simple value → keep in current table
                if tag_counter[column_name] > 1:
                    column_name += "[]"
                if (column_name, column_type) not in tables[table_name]:
                    tables[table_name].append((column_name, column_type))

        if parent_table:
            fk_column = f"{parent_table}_ID"
            if (fk_column, "TEXT") not in tables[table_name]:
                tables[table_name].append((fk_column, "TEXT"))
            relationships.add((parent_table, "ID", table_name, fk_column))

    traverse(root)
    return tables, relationships

def write_sql_statements_to_file(table_schemas, relationships, file_path):
    base_name = os.path.basename(file_path)
    output_file_name = f"X6_sql_schema_{base_name}.txt"
    output_file_path = os.path.join(os.path.dirname(file_path), output_file_name)

    with open(output_file_path, 'w') as file:
        # CREATE TABLES
        for table_name, columns in table_schemas.items():
            column_defs = ', '.join([f'{name} {type}' for name, type in columns])
            create_sql = f"CREATE TABLE {table_name} ({column_defs});\n"
            file.write(create_sql)

        file.write("\n-- Relationships\n")
        seen = set()
        for parent_table, parent_column, child_table, child_column in relationships:
            rel = (parent_table, parent_column, child_table, child_column)
            if rel not in seen:
                file.write(
                    f"ALTER TABLE {child_table} ADD FOREIGN KEY ({child_column}) REFERENCES {parent_table}({parent_column});\n"
                )
                seen.add(rel)

# === Run it ===
xml_root = parse_xml(xml_file)
table_schemas, relationships = generate_table_schemas(xml_root)
write_sql_statements_to_file(table_schemas, relationships, xml_file)
