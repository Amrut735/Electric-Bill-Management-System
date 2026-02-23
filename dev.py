import subprocess
import sys
import os
import shutil

def run_command(command):
    """Run a command and print its output."""
    try:
        result = subprocess.run(command, shell=True, check=True, text=True, capture_output=True)
        print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {command}")
        print(e.stderr)
        return False

def install():
    """Install dependencies."""
    print("Installing dependencies...")
    return run_command("pip install -r requirements.txt")

def test():
    """Run tests with coverage."""
    print("Running tests...")
    return run_command("python -m pytest test_electric_bill_system.py -v --cov=electric_bill_system")

def lint():
    """Run linting checks."""
    print("Running linting checks...")
    success = True
    success &= run_command("python -m flake8 electric_bill_system.py test_electric_bill_system.py")
    success &= run_command("python -m black --check electric_bill_system.py test_electric_bill_system.py")
    return success

def format():
    """Format code using black."""
    print("Formatting code...")
    return run_command("python -m black electric_bill_system.py test_electric_bill_system.py")

def type_check():
    """Run type checking."""
    print("Running type checks...")
    return run_command("python -m mypy electric_bill_system.py test_electric_bill_system.py")

def clean():
    """Clean up temporary files."""
    print("Cleaning up...")
    dirs_to_remove = ['__pycache__', '.pytest_cache', 'htmlcov']
    files_to_remove = ['.coverage']
    
    for dir_name in dirs_to_remove:
        if os.path.exists(dir_name):
            shutil.rmtree(dir_name)
            print(f"Removed directory: {dir_name}")
    
    for file_name in files_to_remove:
        if os.path.exists(file_name):
            os.remove(file_name)
            print(f"Removed file: {file_name}")
    
    # Remove .pyc files
    for root, dirs, files in os.walk('.'):
        for file in files:
            if file.endswith('.pyc'):
                os.remove(os.path.join(root, file))
                print(f"Removed file: {file}")

def main():
    """Main function to handle commands."""
    if len(sys.argv) < 2:
        print("Usage: python dev.py [install|test|lint|format|type-check|clean]")
        return

    command = sys.argv[1].lower()
    commands = {
        'install': install,
        'test': test,
        'lint': lint,
        'format': format,
        'type-check': type_check,
        'clean': clean
    }

    if command in commands:
        success = commands[command]()
        sys.exit(0 if success else 1)
    else:
        print(f"Unknown command: {command}")
        print("Available commands: install, test, lint, format, type-check, clean")
        sys.exit(1)

if __name__ == '__main__':
    main() 