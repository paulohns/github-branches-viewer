# -*- coding: utf-8 -*-
from flask import Flask, render_template, request
import os
import re
import shutil
import subprocess
import requests
import certifi
from dotenv import load_dotenv
from urllib.parse import urlparse

load_dotenv()
app = Flask(__name__)


def get_all_branches(repo_url: str, verify=None):
    git_path = shutil.which('git')
    if git_path is None:
        owner_repo = parse_github_owner_repo(repo_url)
        if owner_repo:
            owner, repo = owner_repo
            return get_github_branches(owner, repo, verify=verify)
        raise EnvironmentError('Git CLI não está instalado ou não está no PATH. Instale git ou use um repositório GitHub válido para fallback via API.')

    env = os.environ.copy()
    if verify is False:
        env['GIT_SSL_NO_VERIFY'] = '1'
    elif verify is not None:
        env['GIT_SSL_CAINFO'] = verify

    command = [git_path, 'ls-remote', '--heads', repo_url]
    result = subprocess.run(command, capture_output=True, text=True, env=env)
    if result.returncode != 0:
        stderr = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f'Erro ao acessar o repositório Git: {stderr}')

    branches = []
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].startswith('refs/heads/'):
            branches.append(parts[1].replace('refs/heads/', ''))

    return branches


def filter_branches(branch_names):
    forbidden = {'master', 'main', 'desenvolvimento', 'homologacao'}
    prefixes = ('feature/', 'bugfix/')

    filtered = [b for b in branch_names if b.startswith(prefixes) or b not in forbidden]
    return filtered


def parse_repo_url(repo_url: str):
    if not repo_url:
        raise ValueError('Informe a URL completa do repositório Git.')

    repo_url = repo_url.strip()

    if repo_url.startswith('git@'):
        return repo_url

    if repo_url.startswith('git://') or repo_url.startswith('ssh://'):
        return repo_url

    if repo_url.startswith('github.com'):
        repo_url = 'https://' + repo_url

    parsed = urlparse(repo_url)
    if not parsed.scheme or parsed.scheme not in ('http', 'https', 'ssh', 'git'):
        raise ValueError('A URL precisa ser um endereço Git válido, como https://... ou git@github.com:owner/repo.git.')

    if parsed.scheme in ('http', 'https') and parsed.netloc == '':
        raise ValueError('A URL HTTP/HTTPS do repositório está inválida.')

    return repo_url


def parse_github_owner_repo(repo_url: str):
    if repo_url.startswith('git@github.com:'):
        match = re.match(r'git@github\.com:(?P<owner>[^/]+)/(?P<repo>[^/]+?)(?:\.git)?$', repo_url)
        if match:
            return match.group('owner'), match.group('repo')
        return None

    if repo_url.startswith('https://github.com/') or repo_url.startswith('http://github.com/'):
        parsed = urlparse(repo_url)
        path = parsed.path.strip('/')
        parts = path.split('/')
        if len(parts) >= 2:
            owner, repo = parts[0], parts[1]
            if repo.endswith('.git'):
                repo = repo[:-4]
            return owner, repo

    return None


def get_github_branches(owner: str, repo: str, verify=None):
    url = f'https://api.github.com/repos/{owner}/{repo}/branches?per_page=100'
    headers = {'Accept': 'application/vnd.github.v3+json'}
    token = os.getenv('GITHUB_TOKEN', '').strip()
    if token:
        headers['Authorization'] = f'token {token}'

    if verify is False:
        verify_param = False
    else:
        verify_param = os.getenv('GITHUB_CA_BUNDLE') or certifi.where()

    branches = []
    while url:
        response = requests.get(url, headers=headers, timeout=10, verify=verify_param)
        if response.status_code == 401 and token:
            headers.pop('Authorization', None)
            response = requests.get(url, headers=headers, timeout=10, verify=verify_param)
        response.raise_for_status()
        data = response.json()
        branches.extend([item['name'] for item in data])

        link = response.headers.get('Link', '')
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


@app.route('/')
def index():
    repo_url = request.args.get('repo_url') or os.getenv('GITHUB_REPO_URL')
    insecure_param = request.args.get('insecure')
    insecure = bool(insecure_param and insecure_param.lower() in ('1', 'true', 'yes'))

    if not repo_url:
        return render_template('index.html', branches=None, all_branches=None, repo_url=repo_url, error='Informe a URL completa do repositório Git ou defina GITHUB_REPO_URL.', insecure=insecure)

    try:
        repo_url = parse_repo_url(repo_url)
        verify = False if insecure else None
        all_branches = get_all_branches(repo_url, verify=verify)
        branches = filter_branches(all_branches)
    except RuntimeError as e:
        return render_template('index.html', branches=None, all_branches=None, repo_url=repo_url, error=str(e), insecure=insecure)
    except EnvironmentError as e:
        return render_template('index.html', branches=None, all_branches=None, repo_url=repo_url, error=str(e), insecure=insecure)

    return render_template('index.html', branches=branches, all_branches=all_branches, repo_url=repo_url, error=None, insecure=insecure)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
