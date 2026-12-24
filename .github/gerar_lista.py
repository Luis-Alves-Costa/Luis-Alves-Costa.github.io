#!/usr/bin/env python3
"""Gera ficheiros.json com todos os materiais (HTML, PDF, Word, etc.) publicados nos repositórios
públicos do dono deste site. Corre no GitHub Actions (de hora a hora)."""
import datetime
import json
import os
import re
import urllib.request

DONO = os.environ.get("GITHUB_REPOSITORY_OWNER", "Luis-Alves-Costa")
TOKEN = os.environ.get("GH_TOKEN", "")
ESTE_REPO = os.environ.get("GITHUB_REPOSITORY", "").split("/")[-1].lower()

# Tipos de ficheiro que entram no índice geral (a mesma lista está no index.html)
MATERIAL = re.compile(r"\.(html?|pdf|docx?|pptx?|xlsx?|od[tsp]|csv|epub|ggb|nb|cdf|mp4|zip)$", re.I)


def api(caminho):
    pedido = urllib.request.Request("https://api.github.com" + caminho)
    pedido.add_header("Accept", "application/vnd.github+json")
    if TOKEN:
        pedido.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(pedido, timeout=30) as r:
        return json.load(r)


repos = api(f"/users/{DONO}/repos?per_page=100&type=owner")
saida = []
for r in sorted(repos, key=lambda x: x["pushed_at"] or "", reverse=True):
    if r["private"] or r["name"].lower() == ESTE_REPO:
        continue
    try:
        arvore = api(f"/repos/{DONO}/{r['name']}/git/trees/{r['default_branch']}?recursive=1")
        caminhos = [f["path"] for f in arvore.get("tree", []) if f["type"] == "blob"]
    except Exception:
        caminhos = []
    html = sorted(
        (c for c in caminhos if MATERIAL.search(c)),
        key=lambda c: (c.split("/")[-1].lower() != "index.html", c.lower()),
    )
    saida.append({
        "repo": r["name"],
        "descricao": r["description"] or "",
        "pages": bool(r["has_pages"]),
        "atualizado": (r["pushed_at"] or "")[:10],
        "ficheiros": html,
    })

json.dump(
    {"gerado": datetime.date.today().isoformat(), "dono": DONO, "repositorios": saida},
    open("ficheiros.json", "w", encoding="utf-8"),
    ensure_ascii=False,
    indent=1,
)
print(f"{len(saida)} repositórios, {sum(len(x['ficheiros']) for x in saida)} ficheiros")
