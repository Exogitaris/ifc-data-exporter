import ifcopenshell
import json
import sys
import os
import argparse
import re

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

def extract_layers(ifc_file_path, output_file_path, raw_output=False):
    print(f"Loading IFC file: {ifc_file_path}...")
    try:
        model = ifcopenshell.open(ifc_file_path)
    except Exception as e:
        print(f"Error loading IFC file: {e}")
        return

    print("Extracting layers (IfcPresentationLayerWithStyle)...")
    
    layers = model.by_type("IfcPresentationLayerWithStyle")
    print(f"Found {len(layers)} layers.")
    
    layer_data = {}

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

    # Sort
    sorted_data = {}
    for lname in sorted(layer_data.keys()):
        # Sort items by Name
        sorted_data[lname] = sorted(layer_data[lname], key=lambda x: x["Name"])

    print(f"Saving data to {output_file_path}...")
    try:
        with open(output_file_path, 'w', encoding='utf-8') as f:
            if raw_output:
                json.dump(sorted_data, f, indent=4, ensure_ascii=False)
            else:
                json.dump(sorted_data, f, separators=(',', ':'), ensure_ascii=False)
        print("Done!")
    except Exception as e:
        print(f"Error saving JSON file: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract layer data from IFC file.")
    parser.add_argument("input_ifc", help="Path to the input IFC file")
    parser.add_argument("output_json", nargs="?", help="Path to the output JSON file")
    parser.add_argument("--raw", action="store_true", help="Save output in raw (pretty-printed) format")
    
    args = parser.parse_args()
    
    input_ifc = args.input_ifc
    if args.output_json:
        output_json = args.output_json
    else:
        base_name = os.path.splitext(os.path.basename(input_ifc))[0]
        output_json = f"{base_name}_layers.json"
        
    extract_layers(input_ifc, output_json, args.raw)
