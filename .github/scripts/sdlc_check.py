#!/usr/bin/env python3
"""Checagem determinística dos artefatos do SDLC Kodium (roda no CI, só stdlib).

Uso:
  sdlc_check.py arquivos <caminho>...          valida intent.md, spec.md e plan.md
  sdlc_check.py alterados <ref-base>           valida os artefatos alterados desde <ref-base>
  sdlc_check.py pr <arquivo-do-corpo-do-pr>    valida o corpo do PR (demanda, faixa, estágio)

Sai com 1 se houver erro. Avisos não reprovam.
Aceita títulos em PT-BR (padrão Kodium) ou em inglês (padrão do curso AI Native Rails).
"""
import pathlib
import re
import subprocess
import sys

SECOES = {
    "intent.md": [
        ("Problema", "Problem"),
        ("Resultado esperado", "Proposed outcome"),
        ("Usuários e sistemas afetados", "Affected users and systems"),
        ("Restrições", "Constraints"),
        ("Perguntas em aberto", "Open questions"),
    ],
    "spec.md": [
        ("Requisitos", "Requirements"),
        ("Desenho", "Design"),
        ("Pontos de atenção", "Areas of concern"),
        ("Decisões sobre os pontos de atenção", "Decisions on concerns"),
        ("Referências", "References"),
    ],
    "plan.md": [
        ("Arquivos que mudam", "Files that change"),
        ("Ordem do trabalho", "Order of work"),
        ("Riscos", "Risks"),
        ("Prova", "Proof"),
        ("Referências", "References"),
    ],
}
# Solução vazando no intent (aula 3.2c do curso, ampliada para PT-BR)
SOLUCAO = re.compile(
    r"\b(column|coluna|migration|migração|endpoint|controller|model|tabela|table|gem|screen|tela|"
    r"classe|class|schema|jbuilder|rota|route|api/v\d)\b",
    re.I,
)
DEMANDA = re.compile(r"Demanda:[ \t]*[^\s<]+", re.I)


def secoes(texto):
    return [m.group(1).strip() for m in re.finditer(r"^##\s+(.+?)\s*$", texto, re.M)]


def sem_comentarios(texto):
    return re.sub(r"<!--.*?-->", "", texto, flags=re.S)


def checar(caminho: pathlib.Path):
    erros, avisos = [], []
    nome = caminho.name
    if nome not in SECOES or "_modelo" in caminho.parts:
        return erros, avisos
    texto = sem_comentarios(caminho.read_text(encoding="utf-8"))
    achadas = secoes(texto)

    # seções obrigatórias, na ordem
    pos = []
    for pt, en in SECOES[nome]:
        idx = next((i for i, s in enumerate(achadas) if s.lower() in (pt.lower(), en.lower())), None)
        if idx is None:
            erros.append(f"falta a seção '## {pt}'")
        else:
            pos.append(idx)
    if pos != sorted(pos):
        erros.append("as seções estão fora da ordem do modelo")
    if "<" in texto and re.search(r"<[a-zà-ú][^>\n]{2,60}>", texto):
        avisos.append("ainda há marcadores do modelo (<...>) sem preencher")

    pasta = caminho.parent
    if nome == "intent.md":
        cab = texto.split("\n## ", 1)[0]
        if not re.search(r"^#\s+(Intenção|Intent):", cab, re.M):
            erros.append("o título deve começar com '# Intenção:'")
        if not re.search(r"(Autor|Author):\s*\S+", cab):
            erros.append("falta a linha 'Autor: <nome> (<papel>)'")
        if not DEMANDA.search(cab):
            avisos.append("falta 'Demanda: <ID>' na linha de identificação")
        status = re.search(r"Status:\s*(.+)", cab)
        if not status:
            erros.append("falta 'Status:' (rascunho ou aceito)")
        elif re.match(r"(aceito|accepted)", status.group(1), re.I) and not re.search(r"aceito por \S+", status.group(1), re.I):
            avisos.append("status aceito sem 'aceito por <nome> (<papel>) em <data>'")
        corpo = texto.split("\n## ", 1)[-1]
        for linha in corpo.splitlines():
            if linha.strip().startswith(("- (técnica)", "- (tech)", "-(técnica)")):
                continue  # dúvida técnica é bem-vinda em Perguntas em aberto
            m = SOLUCAO.search(linha)
            if m:
                erros.append(f"solução vazando no intent ('{m.group(0)}'): '{linha.strip()[:80]}'. "
                             "Descreva o problema; dúvida técnica vai em Perguntas em aberto com (técnica).")
        if len(texto.splitlines()) > 60:
            avisos.append("o intent passou de 60 linhas: um intent bom cabe numa tela")

    if nome == "spec.md":
        if not (pasta / "intent.md").exists():
            erros.append("não há intent.md na mesma pasta: a spec nasce de um intent aceito")
        if "intent.md" not in texto:
            erros.append("a spec deve citar o intent.md de origem (título ou Referências)")
        reqs = re.findall(r"\*\*R\d+\.?\*\*|^\s*-?\s*R\d+[.:]", texto, re.M)
        if not reqs:
            erros.append("nenhum requisito numerado (R1, R2...)")
        dec = re.split(r"^##\s+(?:Decisões sobre os pontos de atenção|Decisions on concerns)\s*$", texto, flags=re.M)
        if len(dec) > 1:
            bloco = re.split(r"^##\s+", dec[1], flags=re.M)[0]
            itens = [l for l in bloco.splitlines() if re.match(r"\s*(\d+\.|-)\s+\S", l)]
            sem_dono = [l for l in itens if not re.search(r"(Decidido por|Decided by):\s*\S+", l)]
            if sem_dono:
                erros.append(f"{len(sem_dono)} decisão(ões) sem 'Decidido por: <papel> (<nome>)'")
        pa = re.split(r"^##\s+(?:Pontos de atenção|Areas of concern)\s*$", texto, flags=re.M)
        if len(pa) > 1 and not re.search(r"^\s*(\d+\.|-)\s+\S", re.split(r"^##\s+", pa[1], flags=re.M)[0], re.M):
            avisos.append("nenhum ponto de atenção: se a spec não apontou nenhum, desconfie")

    if nome == "plan.md":
        if not (pasta / "spec.md").exists():
            erros.append("não há spec.md na mesma pasta: o plano nasce de uma spec aprovada")
        if not re.search(r"^#\s+(Plano|Plan):.*spec\.md", texto, re.M):
            erros.append("o título deve apontar a origem: '# Plano: <título> (de docs/plans/<slug>/spec.md)'")
        prova = re.split(r"^##\s+(?:Prova|Proof)\s*$", texto, flags=re.M)
        if len(prova) > 1 and "`" not in re.split(r"^##\s+", prova[1], flags=re.M)[0]:
            avisos.append("a seção Prova não tem nenhum comando entre crases")
    return erros, avisos


def checar_pr(corpo: str):
    erros, avisos = [], []
    corpo = sem_comentarios(corpo)
    if not DEMANDA.search(corpo):
        erros.append("o PR precisa de 'Demanda: <ID>' (Kodium Control ou sistema do cliente)")
    if not re.search(r"Faixa:[ \t]*[123]\b", corpo):
        erros.append("o PR precisa de 'Faixa: 1, 2 ou 3'")
    if not re.search(r"Estágio:[ \t]*[^\s<]+", corpo):
        avisos.append("informe o 'Estágio:' (intent, spec, plano, build, correção, incidente, infra)")
    if re.search(r"Faixa:[ \t]*3\b", corpo) and not re.search(r"Rollback:[ \t]*[^\s<]+", corpo):
        erros.append("faixa 3 exige 'Rollback:' descrito no PR")
    return erros, avisos


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    modo, args = argv[1], argv[2:]
    resultados = []
    if modo == "arquivos":
        resultados = [(a, *checar(pathlib.Path(a))) for a in args]
    elif modo == "alterados":
        base = args[0] if args else "origin/main"
        nomes = subprocess.run(["git", "diff", "--name-only", "--diff-filter=AM", f"{base}...HEAD"],
                               capture_output=True, text=True, check=True).stdout.split()
        alvos = [n for n in nomes if n.startswith("docs/plans/") and pathlib.Path(n).name in SECOES]
        resultados = [(a, *checar(pathlib.Path(a))) for a in alvos]
        if not alvos:
            print("nenhum artefato de docs/plans/ alterado")
    elif modo == "pr":
        corpo = pathlib.Path(args[0]).read_text(encoding="utf-8") if args else sys.stdin.read()
        resultados = [("corpo do PR", *checar_pr(corpo))]
    else:
        print(__doc__)
        return 2

    falhou = False
    for alvo, erros, avisos in resultados:
        for e in erros:
            print(f"ERRO  {alvo}: {e}")
        for a in avisos:
            print(f"aviso {alvo}: {a}")
        if not erros and not avisos:
            print(f"ok    {alvo}")
        falhou |= bool(erros)
    return 1 if falhou else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
