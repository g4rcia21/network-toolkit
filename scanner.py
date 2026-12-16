"""
Scanner simples de rede local: descobre hosts ativos (ping) e verifica
portas TCP comuns abertas.

Use APENAS na sua própria rede ou em redes onde você tem autorização.

Exemplos:
    python scanner.py 192.168.0.0/24
    python scanner.py 192.168.0.0/24 --portas 22,80,443
    python scanner.py 192.168.0.1 --sem-ping
"""
import argparse
import ipaddress
import platform
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor

PORTAS_COMUNS = {
    21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS",
    80: "HTTP", 110: "POP3", 135: "MS-RPC", 139: "NetBIOS", 143: "IMAP", 443: "HTTPS",
    445: "SMB", 3306: "MySQL", 3389: "RDP", 8080: "HTTP-alt",
}


def ping(ip: str, timeout_ms: int = 800) -> bool:
    """Envia 1 pacote ICMP Echo Request e retorna True se houver resposta."""
    if platform.system().lower() == "windows":
        comando = ["ping", "-n", "1", "-w", str(timeout_ms), ip]
    else:
        comando = ["ping", "-c", "1", "-W", str(max(1, timeout_ms // 1000)), ip]
    resultado = subprocess.run(comando, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    # No Windows, "Destination host unreachable" também retorna código 0,
    # então conferimos se veio TTL na resposta.
    return resultado.returncode == 0 and "ttl" in resultado.stdout.lower()


def porta_aberta(ip: str, porta: int, timeout: float = 0.5) -> bool:
    """Tenta completar o handshake TCP (SYN, SYN-ACK, ACK) na porta."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        return s.connect_ex((ip, porta)) == 0


def nome_do_host(ip: str) -> str:
    """Consulta DNS reversa (registro PTR)."""
    try:
        return socket.gethostbyaddr(ip)[0]
    except (socket.herror, socket.gaierror):
        return "-"


def escanear_portas(ip: str, portas: list[int]) -> list[int]:
    with ThreadPoolExecutor(max_workers=50) as pool:
        resultados = pool.map(lambda p: (p, porta_aberta(ip, p)), portas)
    return [p for p, aberta in resultados if aberta]


def main():
    parser = argparse.ArgumentParser(description="Scanner de rede local")
    parser.add_argument("alvo", help="IP ou rede em CIDR, ex.: 192.168.0.0/24")
    parser.add_argument("--portas", help="Lista de portas separadas por vírgula (padrão: portas comuns)")
    parser.add_argument("--sem-ping", action="store_true",
                        help="Não faz ping; considera todos os hosts ativos (útil se ICMP estiver bloqueado)")
    args = parser.parse_args()

    rede = ipaddress.IPv4Network(args.alvo, strict=False)
    if rede.num_addresses > 1024:
        parser.error("Rede muito grande. Use no máximo um /22.")

    portas = [int(p) for p in args.portas.split(",")] if args.portas else list(PORTAS_COMUNS)
    ips = [str(ip) for ip in (rede.hosts() if rede.prefixlen < 31 else rede)]

    if args.sem_ping:
        ativos = ips
    else:
        print(f"Procurando hosts ativos em {rede} ({len(ips)} endereços)...")
        with ThreadPoolExecutor(max_workers=100) as pool:
            ativos = [ip for ip, ok in zip(ips, pool.map(ping, ips)) if ok]
        print(f"{len(ativos)} host(s) respondendo ao ping.\n")

    print(f"{'IP':<16}{'Nome (DNS reverso)':<32}Portas abertas")
    print("-" * 72)
    for ip in ativos:
        abertas = escanear_portas(ip, portas)
        if args.sem_ping and not abertas:
            continue
        descricao = ", ".join(f"{p}/{PORTAS_COMUNS.get(p, '?')}" for p in abertas) or "nenhuma"
        print(f"{ip:<16}{nome_do_host(ip)[:30]:<32}{descricao}")


if __name__ == "__main__":
    main()
