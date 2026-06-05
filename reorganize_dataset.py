import os
import shutil
from pathlib import Path

# Define paths
BASE_DIR = Path(r"c:\Users\MADHU\cdv")
DATASET_DIR = BASE_DIR / "dataset"
CARDIO_DIR = DATASET_DIR / "cardiovascular"
DIABETIC_DIR = DATASET_DIR / "diabetic"

def main():
    print("Starting dataset reorganization with consistent naming...")
    
    # Step 1: Move images from Processed_Images to cardiovascular root
    print("\n1. Flattening cardiovascular directory...")
    processed_images_dir = CARDIO_DIR / "Processed_Images"
    
    if processed_images_dir.exists():
        # Get all image files (skip CSV)
        image_files = [f for f in processed_images_dir.iterdir() 
                      if f.is_file() and f.suffix.lower() in ['.jpg', '.png', '.jpeg']]
        
        print(f"   Found {len(image_files)} images in Processed_Images")
        
        # Move images to cardiovascular root
        for img_file in image_files:
            dest = CARDIO_DIR / img_file.name
            shutil.move(str(img_file), str(dest))
        
        # Check if CSV exists and move it too
        csv_file = processed_images_dir / "retina_labels.csv"
        if csv_file.exists():
            shutil.move(str(csv_file), str(CARDIO_DIR / "retina_labels.csv"))
            print("   Moved retina_labels.csv to cardiovascular root")
        
        # Remove empty Processed_Images directory
        processed_images_dir.rmdir()
        print(f"   Removed Processed_Images folder")
    
    # Step 2: Rename cardiovascular images with consistent naming
    print("\n2. Renaming cardiovascular images...")
    cardio_images = sorted([f for f in CARDIO_DIR.iterdir() 
                           if f.is_file() and f.suffix.lower() in ['.jpg', '.png', '.jpeg']])
    
    print(f"   Renaming {len(cardio_images)} cardiovascular images...")
    for i, img_file in enumerate(cardio_images, start=1):
        new_name = f"cardio_{i:04d}{img_file.suffix}"
        new_path = CARDIO_DIR / new_name
        img_file.rename(new_path)
        if i % 500 == 0:
            print(f"   Renamed {i}/{len(cardio_images)} images...")
    
    print(f"   Completed renaming cardiovascular images")
    
    # Step 3: Rename diabetic images with consistent naming
    print("\n3. Renaming diabetic images...")
    diabetic_images = sorted([f for f in DIABETIC_DIR.iterdir() 
                             if f.is_file() and f.suffix.lower() in ['.jpg', '.png', '.jpeg']])
    
    print(f"   Renaming {len(diabetic_images)} diabetic images...")
    for i, img_file in enumerate(diabetic_images, start=1):
        new_name = f"diabetic_{i:04d}{img_file.suffix}"
        new_path = DIABETIC_DIR / new_name
        img_file.rename(new_path)
        if i % 500 == 0:
            print(f"   Renamed {i}/{len(diabetic_images)} images...")
    
    print(f"   Completed renaming diabetic images")
    
    print("\n✓ Dataset reorganization completed successfully!")
    print(f"\nFinal structure:")
    print(f"  {CARDIO_DIR}: {len(cardio_images)} images (cardio_0001.jpg, cardio_0002.jpg, ...)")
    print(f"  {DIABETIC_DIR}: {len(diabetic_images)} images (diabetic_0001.png, diabetic_0002.png, ...)")

if __name__ == "__main__":
    main()
