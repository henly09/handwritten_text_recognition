import os
import shutil

def rename_images_from_log_order(folder_path, mapping_list=None):
    """
    Rename images in the folder according to the order in the resize log.
    
    Args:
        folder_path (str): Path to the folder containing images
        mapping_list (list): Optional list of new names in order
    """
    
    # Get all image files in the folder (sorted to maintain consistency)
    image_files = [f for f in os.listdir(folder_path) 
                   if f.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff'))]
    
    # Sort files to ensure consistent ordering
    # This sorts by the timestamp in the filename (Screenshot YYYY-MM-DD HHMMSS.png)
    image_files.sort()
    
    if not image_files:
        print(f"No image files found in {folder_path}")
        return
    
    print(f"Found {len(image_files)} image(s) in the folder")
    print(f"Will rename them to written_txt_1.jpeg through written_txt_{len(image_files)}.jpeg")
    
    # Create backup folder (optional but recommended)
    backup_folder = os.path.join(folder_path, "backup_original_names")
    os.makedirs(backup_folder, exist_ok=True)
    print(f"\n📁 Created backup folder: {backup_folder}")
    
    # Rename files
    renamed_count = 0
    for idx, old_name in enumerate(image_files, 1):
        try:
            # Get file extension
            old_ext = os.path.splitext(old_name)[1]
            new_name = f"written_txt_{idx}.jpeg"
            old_path = os.path.join(folder_path, old_name)
            new_path = os.path.join(folder_path, new_name)
            
            # Create backup copy
            backup_path = os.path.join(backup_folder, old_name)
            shutil.copy2(old_path, backup_path)
            
            # Rename the file
            os.rename(old_path, new_path)
            print(f"[{idx}/{len(image_files)}] ✓ '{old_name}' → '{new_name}'")
            renamed_count += 1
            
        except Exception as e:
            print(f"[{idx}/{len(image_files)}] ✗ Error renaming '{old_name}': {str(e)}")
    
    print(f"\n✅ Successfully renamed {renamed_count}/{len(image_files)} files")
    print(f"📂 Original names backed up in: {backup_folder}")
    
    # Verify the renaming
    verify_files = [f for f in os.listdir(folder_path) if f.startswith('written_txt_')]
    print(f"\n📋 Verification: Found {len(verify_files)} renamed files in folder")

def rename_with_custom_mapping(folder_path, text_descriptions):
    """
    Alternative: Rename using the text descriptions you provided.
    This will create files like "written_txt_1_The_sky_turned_orange_at_dusk.jpeg"
    
    Args:
        folder_path (str): Path to the folder containing images
        text_descriptions (list): List of text descriptions in order
    """
    
    # Get all image files sorted
    image_files = [f for f in os.listdir(folder_path) 
                   if f.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff'))]
    image_files.sort()
    
    if len(image_files) != len(text_descriptions):
        print(f"Warning: Found {len(image_files)} images but {len(text_descriptions)} descriptions")
        print("Will rename based on image count")
    
    # Create backup folder
    backup_folder = os.path.join(folder_path, "backup_original_names")
    os.makedirs(backup_folder, exist_ok=True)
    
    renamed_count = 0
    for idx, old_name in enumerate(image_files[:len(text_descriptions)], 1):
        try:
            # Clean the text for filename (remove special characters, replace spaces with underscores)
            text = text_descriptions[idx-1].split(',')[1].strip()  # Get the text part
            clean_text = text.replace(' ', '_').replace('.', '').replace(',', '').lower()
            clean_text = ''.join(c for c in clean_text if c.isalnum() or c == '_')
            clean_text = clean_text[:50]  # Limit length
            
            new_name = f"written_txt_{idx}_{clean_text}.jpeg"
            old_path = os.path.join(folder_path, old_name)
            new_path = os.path.join(folder_path, new_name)
            
            # Backup
            backup_path = os.path.join(backup_folder, old_name)
            shutil.copy2(old_path, backup_path)
            
            # Rename
            os.rename(old_path, new_path)
            print(f"[{idx}/{len(image_files)}] ✓ '{old_name}' → '{new_name}'")
            renamed_count += 1
            
        except Exception as e:
            print(f"[{idx}/{len(image_files)}] ✗ Error: {str(e)}")
    
    print(f"\n✅ Successfully renamed {renamed_count} files")

def main():
    """Main function to run the renaming script"""
    
    # Your folder path
    folder_path = r"C:\Users\User\Desktop\eric_hand_to_text\cropped_images"
    
    # Check if folder exists
    if not os.path.exists(folder_path):
        print(f"Error: Folder '{folder_path}' does not exist")
        print("Please check the path and try again.")
        return
    
    print("=" * 60)
    print("IMAGE RENAMING SCRIPT")
    print("=" * 60)
    print(f"📁 Target folder: {folder_path}")
    print()
    
    # Option 1: Simple sequential renaming (written_txt_1.jpeg, written_txt_2.jpeg, etc.)
    print("Option 1: Simple sequential renaming")
    print("This will rename files to: written_txt_1.jpeg, written_txt_2.jpeg, ...")
    response = input("\nContinue with simple renaming? (y/n): ")
    
    if response.lower() == 'y':
        rename_images_from_log_order(folder_path)
    else:
        print("\nOption 2: Rename with text descriptions (longer filenames)")
        print("This will create files like: written_txt_1_the_sky_turned_orange.jpeg")
        response2 = input("Continue with descriptive renaming? (y/n): ")
        
        if response2.lower() == 'y':
            # The text descriptions you provided (first 70 lines)
            text_descriptions = [
                "written_txt_1.jpeg,The sky turned orange at dusk.",
                "written_txt_2.jpeg,She closed the book softly.",
                "written_txt_3.jpeg,Rain tapped on the window.",
                # ... add all 70 descriptions
            ]
            
            # For brevity, I'll show how to read from a file instead
            print("\nPlease save your text descriptions in a file named 'descriptions.txt'")
            print("Each line should be in format: written_txt_X.jpeg,Description text")
            
            desc_file = os.path.join(folder_path, "descriptions.txt")
            if os.path.exists(desc_file):
                with open(desc_file, 'r', encoding='utf-8') as f:
                    descriptions = f.readlines()
                rename_with_custom_mapping(folder_path, descriptions)
            else:
                print(f"File not found: {desc_file}")
                print("Using simple sequential renaming instead.")
                rename_images_from_log_order(folder_path)
        else:
            print("Operation cancelled.")

if __name__ == "__main__":
    main()