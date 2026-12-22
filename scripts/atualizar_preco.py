"""Lê o preço na API da Kiwify e atualiza o index.html."""
import json, os, re, sys, urllib.parse, urllib.request

API = "https://public-api.kiwify.com/v1"
LINK_ID = "azAiSmf"            # final do link de checkout
MINIMO, MAXIMO = 1000, 9699    # trava em centavos (abaixo do "De R$ 97")

def pedir(url, headers=None, data=None):
    h = {"User-Agent": "hiit-sales-page", **(headers or {})}
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=30) as r:
        return json.load(r)

def preco_do_link(produto):
    link = next((l for l in produto.get("links") or [] if l.get("id") == LINK_ID), None)
    if link is None:
        sys.exit(f"Link {LINK_ID} não encontrado no produto. Nada foi alterado.")
    valor = link.get("price") or produto.get("price")
    print(f"Preço do produto: {produto.get('price')} | preço do link: {link.get('price')}")
    if not isinstance(valor, int) or not MINIMO <= valor <= MAXIMO:
        sys.exit(f"Preço suspeito: {valor!r}. Nada foi alterado.")
    return valor

def achar_produto(auth):
    """Percorre os produtos até achar o que contém o link de checkout."""
    for pagina in range(1, 11):
        lista = pedir(f"{API}/products?page_size=50&page_number={pagina}", auth).get("data") or []
        if not lista:
            break
        for item in lista:
            produto = pedir(f"{API}/products/{item['id']}", auth)
            if any(l.get("id") == LINK_ID for l in produto.get("links") or []):
                return produto
    sys.exit(f"Nenhum produto com o link {LINK_ID}. Nada foi alterado.")

def aplicar(html, centavos):
    reais, cents = divmod(centavos, 100)
    for nome, texto in (("REAIS", f"{reais}"), ("CENTAVOS", f"{cents:02d}"), ("PRECO", f"{reais},{cents:02d}")):
        html, n = re.subn(f"(<!--{nome}-->).*?(<!--/{nome}-->)", rf"\g<1>{texto}\g<2>", html)
        if n == 0:
            sys.exit(f"Marcador {nome} sumiu do index.html.")
    return html

def main():
    e = os.environ
    corpo = urllib.parse.urlencode({"client_id": e["KIWIFY_CLIENT_ID"], "client_secret": e["KIWIFY_CLIENT_SECRET"]}).encode()
    token = pedir(f"{API}/oauth/token", {"Content-Type": "application/x-www-form-urlencoded"}, corpo)["access_token"]
    auth = {"Authorization": f"Bearer {token}", "x-kiwify-account-id": e["KIWIFY_ACCOUNT_ID"]}
    produto = achar_produto(auth)
    with open("index.html", encoding="utf-8", newline="") as f:
        html = f.read()
    novo = aplicar(html, preco_do_link(produto))
    if novo != html:
        with open("index.html", "w", encoding="utf-8", newline="") as f:
            f.write(novo)

if __name__ == "__main__":
    main()
