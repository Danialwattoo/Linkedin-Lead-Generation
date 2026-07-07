import sys
import subprocess

def run_script(step_name, command):
    print(f"\n>>> Running: {step_name}...")
    try:
        subprocess.run(command, check=True)
        print(f"✓ {step_name} finished successfully.")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Error in {step_name}: Script exited with code {e.returncode}.", file=sys.stderr)
        return False
    except Exception as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        return False

def main():
    python = sys.executable

    pipeline = [
        ("Fetch Profiles", [python, "-m", "src.fetch_profiles"]),
        ("Normalize Profiles", [python, "-m", "src.normalize_profiles"]),
        ("Save to MongoDB", [python, "-m", "src.save_to_mongodb"])
    ]

    for name, cmd in pipeline:
        if not run_script(name, cmd):
            print("\nPipeline failed. Stopping execution.", file=sys.stderr)
            sys.exit(1)

    print("\nPipeline complete! All stages executed successfully.")

if __name__ == "__main__":
    main()
