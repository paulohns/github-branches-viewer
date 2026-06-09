# -*- coding: utf-8 -*-
from flask import Flask, render_template, request
import os
import requests
import certifi
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)

GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')


def get_all_branches(owner: str, repo: str, verify=None):
    url = f"https://api.github.com/repos/{owner}/{repo}/branches?per_page=100"
    headers = {'Accept': 'application/vnd.github.v3+json'}
    token = GITHUB_TOKEN.strip() if GITHUB_TOKEN else None
    if token:
        headers['Authorization'] = f'token {token}'

    # If caller did not provide verify, respect environment/default
    if verify is None:
        verify_env = os.getenv('GITHUB_SSL_VERIFY', 'true').lower()
        if verify_env in ('0', 'false', 'no'):
            verify = False
        else:
            verify = os.getenv('GITHUB_CA_BUNDLE') or certifi.where()

    branches = []
    while url:
        try:
            resp = requests.get(url, headers=headers, timeout=10, verify=verify)
            if resp.status_code == 401 and token:
                # Token may be invalid; retry without auth for public repos
                headers.pop('Authorization', None)
                resp = requests.get(url, headers=headers, timeout=10, verify=verify)
            resp.raise_for_status()
            data = resp.json()
            branches.extend([b['name'] for b in data])
        except requests.exceptions.SSLError:
            raise
        except requests.exceptions.RequestException:
            raise

        link = resp.headers.get('Link', '')
        next_url = None
        if 'rel="next"' in link:
            parts = link.split(',')
            for p in parts:
                if 'rel="next"' in p:
                    start = p.find('<') + 1
                    end = p.find('>')
                    next_url = p[start:end]
                    break
        url = next_url

    return branches


def filter_branches(branch_names):
    forbidden = {'master', 'main', 'desenvolvimento', 'homologacao'}
    prefixes = ('feature/', 'bugfix/')

    filtered = [b for b in branch_names if b.startswith(prefixes) or b not in forbidden]
    return filtered


@app.route('/')
def index():
    owner = request.args.get('owner') or os.getenv('GITHUB_OWNER')
    repo = request.args.get('repo') or os.getenv('GITHUB_REPO')
    insecure_param = request.args.get('insecure')
    insecure = bool(insecure_param and insecure_param.lower() in ('1', 'true', 'yes'))

    if not owner or not repo:
        return render_template('index.html', branches=None, owner=owner, repo=repo, error='Informe os parametros owner e repo (query string) ou variaveis de ambiente GITHUB_OWNER e GITHUB_REPO')

    try:
        # allow form/query to override SSL verify for debugging
        verify = False if insecure else None
        all_branches = get_all_branches(owner, repo, verify=verify)
        branches = filter_branches(all_branches)
    except requests.exceptions.SSLError as e:
        msg = (
            f"Erro SSL ao conectar ao GitHub: {e}. "
            "Se estiver em rede corporativa, defina GITHUB_CA_BUNDLE apontando para o CA local, "
            "ou em desenvolvimento defina GITHUB_SSL_VERIFY=false (nao recomendado em producao)."
        )
        return render_template('index.html', branches=None, all_branches=None, owner=owner, repo=repo, error=msg, insecure=insecure)
    except requests.exceptions.RequestException as e:
        return render_template('index.html', branches=None, all_branches=None, owner=owner, repo=repo, error=str(e), insecure=insecure)

    return render_template('index.html', branches=branches, all_branches=all_branches, owner=owner, repo=repo, error=None, insecure=insecure)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
