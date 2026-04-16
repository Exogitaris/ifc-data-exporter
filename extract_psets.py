import ifcopenshell
import ifcopenshell.util.element
import json
import sys
import os
import argparse


def make_serializable(value):
    """Convert IFC values to JSON-serializable types."""
    if value is None:
        return None
    if isinstance(value, (int, float, str, bool)):
        return value
    if isinstance(value, (list, tuple)):
        return [make_serializable(v) for v in value]
    if isinstance(value, dict):
        return {k: make_serializable(v) for k, v in value.items()}
    return str(value)


# Property names to search for
PROP_DESIGNATION = "Označení elementu"
PROP_GROUP = "Skupina elementů"
PROP_NAME = "Název elementu"
GROUP_UNDEFINED = "Bez definované skupiny"

def extract_grouped_data(ifc_file_path, output_file_path, raw_output=False):
    print(f"Loading IFC file: {ifc_file_path}...")
    try:
        model = ifcopenshell.open(ifc_file_path)
    except Exception as e:
        print(f"Error loading IFC file: {e}")
        return

    print(f"Extracting data based on '{PROP_GROUP}' and '{PROP_DESIGNATION}'...")
    
    # Structure: { "GroupName": ["ItemName1", "ItemName2", ...] }
    grouped_data = {}
    
    products = model.by_type("IfcProduct")
    total_products = len(products)
    print(f"Scanning {total_products} products...")

    count_found = 0

    for i, product in enumerate(products):
        psets = ifcopenshell.util.element.get_psets(product)
        
        designation_value = None
        group_value = None
        name_value = None
        
        # Search for the specific properties in all property sets
        for pset_name, props in psets.items():
            if PROP_DESIGNATION in props:
                designation_value = props[PROP_DESIGNATION]
            if PROP_GROUP in props:
                group_value = props[PROP_GROUP]
            if PROP_NAME in props:
                name_value = props[PROP_NAME]
        
        target_group = None
        item_name = None

        if group_value:
            target_group = group_value
            # User specified "Name of the item is Označení elementu"
            item_name = designation_value if designation_value else f"UNKNOWN ({product.Name})"
        else:
            target_group = GROUP_UNDEFINED
            # If this element will have value Název elementu, than the value will be name of the element. 
            # Otherwise the name of the element will be LocalId
            item_name = name_value if name_value else str(product.id())

        # Collect all property sets for this element
        property_sets = {}
        for pset_name, props in psets.items():
            serializable_props = {}
            for prop_name, prop_value in props.items():
                if prop_name == "id":
                    continue
                serializable_props[prop_name] = make_serializable(prop_value)
            property_sets[pset_name] = serializable_props

        # Ensure the group exists in our dictionary
        if target_group not in grouped_data:
            grouped_data[target_group] = []
        
        element_data = {
            "Name": item_name,
            "LocalId": product.id(),
            "Type": product.is_a(),
            "PropertySets": property_sets
        }

        grouped_data[target_group].append(element_data)
        count_found += 1

        if (i + 1) % 1000 == 0:
            print(f"Processed {i + 1}/{total_products} elements...")

    print(f"Found {count_found} elements with '{PROP_GROUP}'.")
    print(f"Found {len(grouped_data)} unique groups.")

    # Sort the data for better readability
    sorted_data = {}
    for group in sorted(grouped_data.keys()):
        sorted_data[group] = sorted(grouped_data[group], key=lambda x: x["Name"])

    print(f"Saving data to {output_file_path}...")
    
    try:
        with open(output_file_path, 'w', encoding='utf-8') as f:
            if raw_output:
                json.dump(sorted_data, f, indent=4, ensure_ascii=False)
            else:
                # Use separators to remove whitespace for smaller file size (one line)
                json.dump(sorted_data, f, separators=(',', ':'), ensure_ascii=False)
        print("Done!")
    except Exception as e:
        print(f"Error saving JSON file: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract grouped data from IFC file.")
    parser.add_argument("input_ifc", help="Path to the input IFC file")
    parser.add_argument("output_json", nargs="?", help="Path to the output JSON file")
    parser.add_argument("--raw", action="store_true", help="Save output in raw (pretty-printed) format")
    
    args = parser.parse_args()
    
    input_ifc = args.input_ifc
    if args.output_json:
        output_json = args.output_json
    else:
        base_name = os.path.splitext(os.path.basename(input_ifc))[0]
        output_json = f"{base_name}_grouped.json"
        
    extract_grouped_data(input_ifc, output_json, args.raw)
