import xml.etree.ElementTree as ET
import hashlib
import json

file_path1 = r"C:\Users\Leo Courant\Desktop\AI_software\genAI\data_folder\1recipe_col_result.xml"
file_path2 = r"C:\Users\Leo Courant\Desktop\AI_software\genAI\data_folder\2recipe_collection.xml"

def get_structure_signature(element):
    """
    Recursively returns a structure signature that ignores repeated tags,
    and preserves only the unique set of child tag names and their structure.
    """
    child_structures = {}
    for child in element:
        sig = get_structure_signature(child)
        if child.tag not in child_structures:
            child_structures[child.tag] = sig

    return (
        element.tag,
        tuple(sorted(element.attrib.keys())),
        tuple(sorted(child_structures.values()))
    )

def hash_structure(signature):
    """
    Serialize and hash the structure for efficient comparison.
    """
    signature_json = json.dumps(signature, sort_keys=True)
    return hashlib.sha256(signature_json.encode('utf-8')).hexdigest()

def get_xml_structure_hash(file_path):
    root = ET.parse(file_path).getroot()
    signature = get_structure_signature(root)
    return hash_structure(signature)

def is_structure_match(file1, file2):
    return get_xml_structure_hash(file1) == get_xml_structure_hash(file2)

# === Run Comparison ===
if is_structure_match(file_path1, file_path2):
    print("✅ Match!")
else:
    print("❌ Mismatch.")
