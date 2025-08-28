# Instructions

## Install and run

### install  python and poetry etc
        
        python3 -m venv .venv
        source ./.venv/bin/activate
        python3 -m pip install poetry
        python3 -m poetry install

Create and Edit the .env files:

* .env
* .env.client
        
Start the server

        python3 -m main --api --reload

Start client

        python3 cli_call_api.py

        