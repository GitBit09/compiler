# compiler/utils.py
import docker
import uuid
import os
import tempfile
import shutil

# Map your supported languages to Docker images and commands
LANGUAGE_DOCKER_IMAGE_MAP = {
    "python": {
        "image": "python:3.10-alpine",
        "cmd": "python /code/Main.py"
    },
    "cpp": {
        "image": "gcc:latest",
        "cmd": "sh -c 'g++ /code/main.cpp -o /code/a.out && timeout 5s /code/a.out'"
    }
}

def run_code_in_docker(code: str, language: str):
    client = docker.from_env()
    container = None
    temp_dir = tempfile.mkdtemp()
    
    try:
        # Pick the image/command
        if language not in LANGUAGE_DOCKER_IMAGE_MAP:
            return {"error": "Unsupported language"}
        
        img_info = LANGUAGE_DOCKER_IMAGE_MAP[language]
        image = img_info["image"]
        cmd = img_info["cmd"]
        
        # Write code file in temp dir
        ext = ".py" if language == "python" else ".cpp"
        code_file = os.path.join(temp_dir, f"Main{ext}")
        with open(code_file, "w") as f:
            f.write(code)
        
        # Run docker container mounting the temp dir
        container = client.containers.run(
            image=image,
            command=cmd,
            detach=True,
            volumes={temp_dir: {'bind': '/code', 'mode': 'rw'}},
            mem_limit='256m',
            cpu_period=100000,
            cpu_quota=50000
        )
        
        # Wait for process to finish
        result = container.wait(timeout=10)
        output = container.logs(stdout=True, stderr=False).decode()
        errors = container.logs(stdout=False, stderr=True).decode()
        
        return {
            "output": output,
            "errors": errors,
            "exit_code": result.get("StatusCode")
        }
    
    except Exception as e:
        return {"error": str(e)}
    
    finally:
        if container:
            container.remove(force=True)
        shutil.rmtree(temp_dir, ignore_errors=True)
