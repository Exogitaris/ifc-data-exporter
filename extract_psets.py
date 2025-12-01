import ifcopenshell
import ifcopenshell.util.element
import json
import sys
import os

# Property names to search for
PROP_DESIGNATION = "Označení elementu"
PROP_GROUP = "Skupina elementů"

def extract_grouped_data(ifc_file_path, output_file_path):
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
        
        # Search for the specific properties in all property sets
        for pset_name, props in psets.items():
            if PROP_DESIGNATION in props:
                designation_value = props[PROP_DESIGNATION]
            if PROP_GROUP in props:
                group_value = props[PROP_GROUP]
        
        # We only care if we have the group value
        if group_value:
            # Ensure the group exists in our dictionary
            if group_value not in grouped_data:
                grouped_data[group_value] = []
            
            # Determine the item name
            # User specified "Name of the item is Označení elementu"
            # If designation is missing, we might want to fallback or record it as None
            item_name = designation_value if designation_value else f"UNKNOWN ({product.Name})"
            
            grouped_data[group_value].append({
                "Name": item_name,
                "LocalId": product.id()
            })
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
            # Use separators to remove whitespace for smaller file size (one line)
            json.dump(sorted_data, f, separators=(',', ':'), ensure_ascii=False)
        print("Done!")
    except Exception as e:
        print(f"Error saving JSON file: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python extract_grouped.py <path_to_ifc_file> [output_json_path]")
    else:
        input_ifc = sys.argv[1]
        if len(sys.argv) >= 3:
            output_json = sys.argv[2]
        else:
            base_name = os.path.splitext(os.path.basename(input_ifc))[0]
            output_json = f"{base_name}_grouped.json"
            
        extract_grouped_data(input_ifc, output_json)
