import os
from PIL import Image
from pathlib import Path

def resize_images_to_800x96(folder_path, output_folder=None, maintain_aspect=False):
    """
    Resize all images in a folder to 800x96 resolution.
    
    Args:
        folder_path (str): Path to the folder containing images
        output_folder (str, optional): Path to save resized images. If None, overwrites original
        maintain_aspect (bool): If True, maintain aspect ratio and pad/crop to fit 800x96
                               If False, stretch to exact dimensions
    """
    
    # Supported image formats
    supported_formats = ('.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp', '.gif')
    
    # Create output folder if specified
    if output_folder:
        os.makedirs(output_folder, exist_ok=True)
    
    # Get all image files in the folder
    image_files = []
    for file in os.listdir(folder_path):
        if file.lower().endswith(supported_formats):
            image_files.append(file)
    
    if not image_files:
        print(f"No image files found in {folder_path}")
        return
    
    print(f"Found {len(image_files)} image(s) to resize")
    target_size = (800, 96)
    
    for idx, filename in enumerate(image_files, 1):
        try:
            # Open image
            img_path = os.path.join(folder_path, filename)
            img = Image.open(img_path)
            
            # Convert to RGB if necessary (for PNG with transparency)
            if img.mode in ('RGBA', 'LA', 'P'):
                rgb_img = Image.new('RGB', img.size, (255, 255, 255))
                rgb_img.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = rgb_img
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            original_size = img.size
            
            if maintain_aspect:
                # Maintain aspect ratio by cropping to fit
                original_ratio = original_size[0] / original_size[1]
                target_ratio = target_size[0] / target_size[1]
                
                if original_ratio > target_ratio:
                    # Image is wider - crop width
                    new_width = int(original_size[1] * target_ratio)
                    left = (original_size[0] - new_width) // 2
                    img = img.crop((left, 0, left + new_width, original_size[1]))
                else:
                    # Image is taller - crop height
                    new_height = int(original_size[0] / target_ratio)
                    top = (original_size[1] - new_height) // 2
                    img = img.crop((0, top, original_size[0], top + new_height))
                
                # Resize to exact dimensions
                img = img.resize(target_size, Image.Resampling.LANCZOS)
            else:
                # Stretch to exact dimensions
                img = img.resize(target_size, Image.Resampling.LANCZOS)
            
            # Determine save path
            if output_folder:
                save_path = os.path.join(output_folder, filename)
            else:
                # Create backup of original files by renaming?
                # For safety, we'll save with a suffix if overwriting
                name, ext = os.path.splitext(filename)
                save_path = os.path.join(folder_path, f"{name}_resized{ext}")
                print(f"  Warning: Saving as '{name}_resized{ext}' to preserve original")
            
            # Save resized image
            img.save(save_path, quality=95, optimize=True)
            print(f"[{idx}/{len(image_files)}] Resized '{filename}' ({original_size[0]}x{original_size[1]}) → 800x96")
            
        except Exception as e:
            print(f"[{idx}/{len(image_files)}] Error processing '{filename}': {str(e)}")
    
    print("\n✅ Resizing complete!")

def main():
    """Main function to run the script"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Resize all images in a folder to 800x96 resolution')
    parser.add_argument('folder', nargs='?', default='.', 
                       help='Path to folder containing images (default: current directory)')
    parser.add_argument('-o', '--output', help='Output folder for resized images (optional)')
    parser.add_argument('-a', '--maintain-aspect', action='store_true',
                       help='Maintain aspect ratio by cropping instead of stretching')
    
    args = parser.parse_args()
    
    # Use current directory if no folder specified
    folder_path = args.folder
    
    if not os.path.exists(folder_path):
        print(f"Error: Folder '{folder_path}' does not exist")
        return
    
    resize_images_to_800x96(folder_path, args.output, args.maintain_aspect)

if __name__ == "__main__":
    main()