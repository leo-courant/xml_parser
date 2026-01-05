# XML Schemas

This folder contains XML structure signatures and metadata for different XML document types.

## Contents

- **`file_type_1.sig`** - Structure signature for recipe_collection XML files
- **`file_type_2.sig`** - Structure signature for recipe result XML files  
- **`structure_map.json`** - Maps signature files to their original XML source files

## Purpose

These signature files store:
- SHA-256 hash of the XML structure
- Hierarchical representation of elements and attributes
- Reference to the original file that generated the signature

This enables:
- Quick identification of XML document types
- Structure validation and comparison
- Template matching for automated processing
