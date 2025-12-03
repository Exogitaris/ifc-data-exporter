import ifcopenshell
import ifcopenshell.util.element
import json
import sys
import os
import argparse
import re

# Property names to search for (Psets)
PROP_DESIGNATION = "Označení elementu"
PROP_GROUP = "Skupina elementů"
PROP_NAME = "Název elementu"
GROUP_UNDEFINED = "Bez definované skupiny"

def get_products_from_layer_item(model, item):
    products = set()
    # If item is IfcRepresentation
    if item.is_a("IfcRepresentation"):
        # IfcRepresentation is used by IfcProductDefinitionShape
        users = model.get_inverse(item)
        for user in users:
            if user.is_a("IfcProductDefinitionShape"):
                # IfcProductDefinitionShape is used by IfcProduct
                shape_users = model.get_inverse(user)
                for shape_user in shape_users:
                    if shape_user.is_a("IfcProduct"):
                        products.add(shape_user)
            elif user.is_a("IfcShapeAspect"):
                 # IfcShapeAspect is part of IfcProductDefinitionShape usually
                 pass
    
    # If item is IfcRepresentationItem (geometry)
    elif item.is_a("IfcRepresentationItem"):
        # Used by IfcRepresentation
        users = model.get_inverse(item)
        for user in users:
            if user.is_a("IfcRepresentation"):
                products.update(get_products_from_layer_item(model, user))
                
    return products

def save_json(data, file_path, raw_output):
    print(f"Saving data to {file_path}...")
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            if raw_output:
                json.dump(data, f, indent=4, ensure_ascii=False)
            else:
                json.dump(data, f, separators=(',', ':'), ensure_ascii=False)
        print("Done!")
    except Exception as e:
        print(f"Error saving JSON file: {e}")

def extract_data(ifc_file_path, output_base_path, raw_output=False):
    print(f"Loading IFC file: {ifc_file_path}...")
    try:
        model = ifcopenshell.open(ifc_file_path)
    except Exception as e:
        print(f"Error loading IFC file: {e}")
        return

    # --- LAYERS EXTRACTION ---
    print("Extracting layers (IfcPresentationLayerWithStyle)...")
    layers = model.by_type("IfcPresentationLayerWithStyle")
    print(f"Found {len(layers)} layers.")
    
    layer_data = {}
    if len(layers) > 0:
        for i, layer in enumerate(layers):
            layer_name = layer.Name
            # Remove prefix {number}_ if present
            clean_layer_name = re.sub(r'^\d+_', '', layer_name)

            assigned_items = layer.AssignedItems
            
            if clean_layer_name not in layer_data:
                layer_data[clean_layer_name] = []
                
            # Find products for this layer
            layer_products = set()
            for item in assigned_items:
                found = get_products_from_layer_item(model, item)
                layer_products.update(found)
                
            for product in layer_products:
                local_id = product.id()
                item_name = f"{clean_layer_name} - {local_id}"
                layer_data[clean_layer_name].append({
                    "Name": item_name,
                    "LocalId": local_id
                })
                
            if (i + 1) % 10 == 0:
                print(f"Processed {i + 1}/{len(layers)} layers...")

        # Sort Layers
        sorted_layer_data = {}
        for lname in sorted(layer_data.keys()):
            sorted_layer_data[lname] = sorted(layer_data[lname], key=lambda x: x["Name"])
        
        # Save Layers if not empty
        if sorted_layer_data:
            layer_output_file = f"{output_base_path}_layers.json"
            save_json(sorted_layer_data, layer_output_file, raw_output)
        else:
            print("No layer data found, skipping layer file creation.")
    else:
        print("No layers found in IFC.")

    # --- PSETS EXTRACTION ---
    print(f"Extracting pset data based on '{PROP_GROUP}' and '{PROP_DESIGNATION}'...")
    
    grouped_pset_data = {}
    products = model.by_type("IfcProduct")
    total_products = len(products)
    print(f"Scanning {total_products} products for psets...")

    count_found_psets = 0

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
            item_name = designation_value if designation_value else f"UNKNOWN ({product.Name})"
        else:
            target_group = GROUP_UNDEFINED
            item_name = name_value if name_value else str(product.id())

        # Ensure the group exists in our dictionary
        if target_group not in grouped_pset_data:
            grouped_pset_data[target_group] = []
        
        grouped_pset_data[target_group].append({
            "Name": item_name,
            "LocalId": product.id()
        })
        count_found_psets += 1

        if (i + 1) % 1000 == 0:
            print(f"Processed {i + 1}/{total_products} elements for psets...")

    print(f"Found {count_found_psets} elements for psets.")
    print(f"Found {len(grouped_pset_data)} unique pset groups.")

    # Sort Psets
    sorted_pset_data = {}
    for group in sorted(grouped_pset_data.keys()):
        sorted_pset_data[group] = sorted(grouped_pset_data[group], key=lambda x: x["Name"])

    # Save Psets if not empty
    if sorted_pset_data:
        pset_output_file = f"{output_base_path}_psets.json"
        save_json(sorted_pset_data, pset_output_file, raw_output)
    else:
        print("No pset data found, skipping pset file creation.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract layers and psets data from IFC file.")
    parser.add_argument("input_ifc", help="Path to the input IFC file")
    parser.add_argument("output_base", nargs="?", help="Base path for the output JSON files (without extension)")
    parser.add_argument("--raw", action="store_true", help="Save output in raw (pretty-printed) format")
    
    args = parser.parse_args()
    
    input_ifc = args.input_ifc
    if args.output_base:
        output_base = args.output_base
        # If user provided an extension by mistake, strip it
        if output_base.lower().endswith('.json'):
            output_base = os.path.splitext(output_base)[0]
    else:
        output_base = os.path.splitext(os.path.basename(input_ifc))[0]
        
    extract_data(input_ifc, output_base, args.raw)
