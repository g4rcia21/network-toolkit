"""
Analisador de redes Wi-Fi (Windows).

Lista as redes Wi-Fi próximas com SSID, BSSID (MAC do access point), sinal,
canal, banda e segurança, e mostra a ocupação dos canais para ajudar a
escolher o canal menos congestionado.

Usa o comando do Windows:  netsh wlan show networks mode=bssid

Exemplos:
    python wifi_analyzer.py
    python wifi_analyzer.py --csv redes.csv
"""
import argparse
import csv
import platform
import re
import subprocess
from collections import Counter

# Canais de 2,4 GHz que não se sobrepõem (largura de 20 MHz)
CANAIS_SEM_SOBREPOSICAO_24 = (1, 6, 11)


def executar_netsh() -> str:
    resultado = subprocess.run(
        ["netsh", "wlan", "show", "networks", "mode=bssid"],
        capture_output=True, text=True, encoding="cp850", errors="replace",
    )
    if resultado.returncode != 0:
        raise RuntimeError("Falha ao executar netsh. O adaptador Wi-Fi está ligado?\n" + resultado.stdout)
    return resultado.stdout


def parse_netsh(saida: str) -> list[dict]:
    """
    Interpreta a saída do netsh. Funciona com Windows em português e em inglês,
    pois procura os campos por padrões (ex.: "Sinal"/"Signal", "Canal"/"Channel").
    """
    redes = []
    ssid_atual, seguranca_atual = "", ""
    ap = None

    for linha in saida.splitlines():
        linha = linha.strip()
        if not linha or ":" not in linha:
            continue
        chave, valor = (parte.strip() for parte in linha.split(":", 1))
        chave_l = chave.lower()

        if re.match(r"^ssid \d+", chave_l):
            ssid_atual = valor or "(rede oculta)"
        elif chave_l.startswith(("autentica", "authentication")):
            seguranca_atual = valor
        elif re.match(r"^bssid \d+", chave_l):
            ap = {"ssid": ssid_atual, "bssid": valor, "seguranca": seguranca_atual,
                  "sinal": None, "canal": None, "banda": None, "padrao": ""}
            redes.append(ap)
        elif ap is not None:
            if chave_l.startswith(("sinal", "signal")):
                ap["sinal"] = int(valor.rstrip("%"))
            elif chave_l.startswith(("canal", "channel")) and valor.isdigit():
                ap["canal"] = int(valor)
            elif chave_l.startswith(("tipo de r", "radio type")):
                ap["padrao"] = valor
            elif chave_l.startswith(("banda", "band")):
                ap["banda"] = valor

    for ap in redes:
        if not ap["banda"] and ap["canal"]:
            ap["banda"] = banda_por_canal(ap["canal"])
    return redes


def banda_por_canal(canal: int) -> str:
    """Estimativa da banda pelo número do canal."""
    if 1 <= canal <= 14:
        return "2.4 GHz"
    if 32 <= canal <= 177:
        return "5 GHz"
    return "?"


def sinal_para_dbm(sinal_pct: int) -> int:
    """Aproximação usada pelo Windows: 0% = -100 dBm, 100% = -50 dBm."""
    return int(sinal_pct / 2 - 100)


def qualidade(dbm: int) -> str:
    if dbm >= -60:
        return "Ótimo"
    if dbm >= -70:
        return "Bom"
    if dbm >= -80:
        return "Fraco"
    return "Muito fraco"


def melhor_canal_24(redes: list[dict]) -> int:
    """
    Sugere o canal de 2,4 GHz (1, 6 ou 11) menos ocupado. Um AP interfere nos
    canais até 4 posições de distância, então contamos a sobreposição.
    """
    interferencia = {c: 0 for c in CANAIS_SEM_SOBREPOSICAO_24}
    for ap in redes:
        if ap["canal"] and ap["canal"] <= 14:
            for c in interferencia:
                if abs(ap["canal"] - c) <= 4:
                    interferencia[c] += 1
    return min(interferencia, key=interferencia.get)


def main():
    parser = argparse.ArgumentParser(description="Analisador de redes Wi-Fi (Windows)")
    parser.add_argument("--csv", metavar="ARQUIVO", help="Salva o resultado em CSV")
    args = parser.parse_args()

    if platform.system() != "Windows":
        parser.error("Esta ferramenta usa o netsh e funciona apenas no Windows.")

    redes = parse_netsh(executar_netsh())
    if not redes:
        print("Nenhuma rede encontrada. Verifique se o Wi-Fi está ligado "
              "(e, no Windows 11, se o acesso à Localização está permitido).")
        return

    redes.sort(key=lambda r: r["sinal"] or 0, reverse=True)

    print(f"\n{'SSID':<26}{'BSSID':<19}{'Sinal':>6}{'dBm':>6}  {'Qualidade':<12}"
          f"{'Canal':>5}  {'Banda':<9}{'Padrão':<10}Segurança")
    print("-" * 115)
    for r in redes:
        dbm = sinal_para_dbm(r["sinal"] or 0)
        print(f"{r['ssid'][:25]:<26}{r['bssid']:<19}{r['sinal'] or 0:>5}%{dbm:>6}  "
              f"{qualidade(dbm):<12}{r['canal'] or '-':>5}  {r['banda'] or '?':<9}"
              f"{r['padrao'][:9]:<10}{r['seguranca']}")

    print("\nOcupação dos canais:")
    ocupacao = Counter(r["canal"] for r in redes if r["canal"])
    for canal in sorted(ocupacao):
        print(f"  Canal {canal:>3} ({banda_por_canal(canal)}): {'#' * ocupacao[canal]} {ocupacao[canal]}")

    if any(r["canal"] and r["canal"] <= 14 for r in redes):
        print(f"\nCanal de 2,4 GHz menos congestionado (entre 1, 6 e 11): {melhor_canal_24(redes)}")

    abertas = [r["ssid"] for r in redes if r["seguranca"].lower() in ("aberta", "abrir", "open")]
    if abertas:
        print(f"Atenção: redes sem criptografia encontradas: {', '.join(sorted(set(abertas)))}")

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            escritor = csv.DictWriter(f, fieldnames=list(redes[0].keys()))
            escritor.writeheader()
            escritor.writerows(redes)
        print(f"\nResultado salvo em {args.csv}")
    print()


if __name__ == "__main__":
    main()
