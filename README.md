# XML to SQL Schema Converter

A Python tool that automatically parses XML files and generates SQL table schemas with proper relationships, foreign keys, and handling of nested structures.

## Overview

This tool analyzes the structure of XML documents and creates a normalized relational database schema. It intelligently handles:

- **Nested XML elements** → Creates separate tables with foreign key relationships
- **Repeated elements** → Marks columns with `[]` notation for array-like data
- **Complex hierarchies** → Maintains parent-child relationships through foreign keys
- **Automatic normalization** → Generates properly structured relational schemas

## Features

- 🔄 Automatic schema generation from XML structure
- 🔗 Foreign key relationship mapping
- 📊 Handles complex nested hierarchies
- 🏷️ Array notation for repeated elements
- 📝 SQL DDL output (CREATE TABLE and ALTER TABLE statements)

## Project Structure

```
xml-to-sql-converter/
├── xml_to_sql_converter.py    # Main conversion script
├── data_folder/                # Input XML files
│   ├── recipe_collection_*.xml
│   └── aftermath_*.xml
├── xml_templates/              # XML template files (skeleton structures)
│   └── skeleton.xml
├── xml_schemas/                # XML schema signatures and metadata
│   ├── file_type_1.sig
│   ├── file_type_2.sig
│   └── structure_map.json
├── archive/                    # Archived/old versions
├── pyproject.toml             # Project configuration for uv
├── .env.example               # Environment variable template
└── README.md                  # This file
```

## Installation

### Prerequisites

- Python 3.10 or higher
- [uv](https://github.com/astral-sh/uv) package manager

### Setup with uv

1. **Install uv** (if not already installed):
   ```bash
   # Windows (PowerShell)
   powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
   
   # macOS/Linux
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **Clone or navigate to the project directory**:
   ```bash
   cd path/to/xml-to-sql-converter
   ```

3. **Create a virtual environment and sync dependencies**:
   ```bash
   uv venv
   uv sync
   ```

4. **Activate the virtual environment**:
   ```bash
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   
   # macOS/Linux
   source .venv/bin/activate
   ```

## Usage

### Basic Usage

1. **Configure the input file** by editing `xml_to_sql_converter.py` (line 5):
   ```python
   xml_file = r"data_folder/recipe_collection_1.xml"
   ```

2. **Run the converter**:
   ```bash
   python xml_to_sql_converter.py
   ```

3. **Output**: The script generates a SQL schema file in the same directory as your input XML file:
   ```
   data_folder/X6_sql_schema_recipe_collection_1.xml.txt
   ```

### Using Environment Variables (Optional)

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` to set your preferred XML file path

### Example

**Input XML:**
```xml
<RecipeCollection>
  <Recipe>
    <Title>Pasta Carbonara</Title>
    <Ingredients>
      <Ingredient>Pasta</Ingredient>
      <Ingredient>Eggs</Ingredient>
    </Ingredients>
  </Recipe>
</RecipeCollection>
```

**Generated SQL Schema:**
```sql
CREATE TABLE RecipeCollection (ID TEXT, Recipe TEXT);
CREATE TABLE Recipe (ID TEXT, Title TEXT, Ingredients TEXT, RecipeCollection_ID TEXT);
CREATE TABLE Ingredients (ID TEXT, Ingredient[] TEXT, Recipe_ID TEXT);

-- Relationships
ALTER TABLE Recipe ADD FOREIGN KEY (RecipeCollection_ID) REFERENCES RecipeCollection(ID);
ALTER TABLE Ingredients ADD FOREIGN KEY (Recipe_ID) REFERENCES Recipe(ID);
```

## How It Works

1. **Parse XML**: The tool reads and parses the XML file structure
2. **Traverse Elements**: Recursively traverses the XML tree
3. **Identify Patterns**:
   - Simple elements → columns in current table
   - Complex nested elements → new related tables
   - Repeated elements → marked with `[]` notation
4. **Generate Schema**: Creates SQL DDL statements with proper relationships

## XML Templates

The `xml_templates/` folder contains skeleton XML structures that can be used as templates for different XML document types.

## XML Schemas

The `xml_schemas/` folder contains:
- **`.sig` files**: Structure signatures with hash values and hierarchical representations
- **`structure_map.json`**: Mapping between signature files and their source XML files

## Development

### Project managed with uv

This project uses [uv](https://github.com/astral-sh/uv) for fast, reliable Python package management.

### Adding Dependencies

```bash
uv add <package-name>
```

### Running Tests

```bash
uv run pytest
```

## Requirements

- Python standard library only (no external dependencies required)
- Uses: `xml.etree.ElementTree`, `os`, `collections`

## License

This project is open source.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## Troubleshooting

### File Not Found Error
- Ensure the XML file path in the script is correct
- Use absolute paths or verify relative paths from the script location

### Invalid XML Error
- Validate your XML file is well-formed
- Check for proper opening/closing tags

### No Output Generated
- Verify write permissions in the output directory
- Check that the XML file is not empty

## Future Enhancements

- [ ] Command-line argument support
- [ ] Multiple file batch processing
- [ ] Database type selection (PostgreSQL, MySQL, SQLite)
- [ ] Data type inference from XML content
- [ ] Interactive mode for schema customization
- [ ] Direct database schema creation (not just SQL files)
