import xml.etree.ElementTree as ET
import os

xml_file = r"C:\Users\Leo Courant\Desktop\AI_software\genAI\data_folder\1recipe_col_result.xml" # Change me

def parse_xml(file_path):
    tree = ET.parse(file_path)
    root = tree.getroot()
    return root

def generate_table_schemas(root):
    tables = {}
    relationships = []
    column_counts = {}

    def traverse(element, parent_path='', parent_table=None, parent_column=None):
        table_name = parent_path + element.tag

        if table_name not in tables:
            tables[table_name] = [("ID", "TEXT")]
        
        primary_key = None

        for child in element:
            column_name = child.tag
            column_type = "TEXT"

            if column_name in column_counts:
                column_counts[column_name] += 1
            else:
                column_counts[column_name] = 1

            if list(child):
                if column_counts[column_name] > 1:
                    repeated_column_name = f"{column_name}[]"
                    if (repeated_column_name, column_type) not in tables[table_name]:
                        tables[table_name].append((repeated_column_name, column_type))
                    
                    if (column_name, column_type) in tables[table_name]:
                        tables[table_name].remove((column_name, column_type))
                else:
                    if (column_name, column_type) not in tables[table_name]:
                        tables[table_name].append((column_name, column_type))
                
                if not primary_key:
                    primary_key = column_name
                traverse(child, parent_path + column_name + '_', table_name, column_name)
                if parent_table and parent_column:
                    fk_column = f"{parent_table}_ID"
                    if (fk_column, "TEXT") not in tables[table_name]:
                        tables[table_name].append((fk_column, "TEXT"))
                    relationships.append((parent_table, "ID", table_name, fk_column))

                else:
                    if column_counts[column_name] > 1:
                        repeated_column_name = f"{column_name}[]"
                        if (repeated_column_name, column_type) not in tables[table_name]:
                            tables[table_name].append((repeated_column_name, column_type))
                        if (column_name, column_type) in tables[table_name]:
                            tables[table_name].remove((column_name, column_type))
                    else:
                        if (column_name, column_type) not in tables[table_name]:
                            tables[table_name].append((column_name, column_type))
        
        if parent_table and parent_column:
            fk_column = f"{parent_table}_ID"
            if (fk_column, "TEXT") not in tables[table_name]:
                tables[table_name].append((fk_column, "TEXT"))
            relationships.append((parent_table, "ID", table_name, fk_column))

    traverse(root)

    return tables, relationships

def write_sql_statements_to_file(table_schemas, relationships, file_path):
    base_name = os.path.basename(file_path)
    output_file_name = f"X5_sql_schema{base_name}.txt"
    output_file_path = os.path.join(os.path.dirname(file_path), output_file_name)

    with open(output_file_path, 'w') as file:
        for table_name, columns in table_schemas.items():
            column_defs = ', '.join([f'{name} {type}' for name, type in columns])
            create_table_sql = f"CREATE TABLE {table_name} ({column_defs});\n"
            file.write(create_table_sql)

        file.write("\n-- Relationships\n")
        for parent_table, parent_column, child_table, child_column in relationships:
            relationship_sql = f"ALTER TABLE {child_table} ADD FOREIGN KEY ({child_column}) REFERENCES {parent_table}({parent_column});\n"
            file.write(relationship_sql)

xml_root = parse_xml(xml_file)
table_schemas, relationships = generate_table_schemas(xml_root)
write_sql_statements_to_file(table_schemas, relationships, xml_file)
   