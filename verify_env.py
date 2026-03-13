import sys
import importlib.metadata
import importlib.util

def check_package(package_name):
    """Checks if a package is installed and can be imported."""
    try:
        # Check if installed via importlib.metadata
        dist = importlib.metadata.distribution(package_name)
        
        # Mapping common pkg names to import names if necessary
        import_map = {
            'opencv-python': 'cv2',
            'python-dotenv': 'dotenv',
            'PyYAML': 'yaml',
            'scikit-learn': 'sklearn',
            'tensorflow': 'tensorflow',
            'pillow': 'PIL',
            'email-validator': 'email_validator',
            'pydantic': 'pydantic',
            'pydantic-email': 'pydantic'
        }
        
        import_name = import_map.get(package_name.lower(), package_name.replace('-', '_'))
        
        # Check if it can be found
        spec = importlib.util.find_spec(import_name)
        if spec is not None:
            # Try importing it to check for DLL/runtime issues
            __import__(import_name)
            return True, f"OK (v{dist.version})"
        else:
            return False, f"Installed (v{dist.version}) but Import Name '{import_name}' Not Found"
            
    except importlib.metadata.PackageNotFoundError:
        return False, "Not Installed"
    except Exception as e:
        return False, f"Import Error: {str(e)}"

def main():
    print(f"Environment Integrity Check")
    print(f"Python: {sys.version}")
    print(f"Executable: {sys.executable}")
    print("-" * 60)

    try:
        with open('requirements.txt', 'r') as f:
            reqs = []
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                # Simple parser for requirements
                req = line.split('==')[0].split('<')[0].split('>')[0].split('[')[0].strip()
                if req:
                    reqs.append(req)
    except FileNotFoundError:
        print("requirements.txt not found!")
        return

    results = {}
    for req in reqs:
        status, msg = check_package(req)
        results[req] = (status, msg)

    print(f"{'Package':25} | {'Status'}")
    print("-" * 60)
    for req, (status, msg) in results.items():
        icon = "✅" if status else "❌"
        print(f"{icon} {req:22} | {msg}")

if __name__ == "__main__":
    main()
