"""
Calculadora de sub-redes IPv4.

Exemplos:
    python subnet_calc.py 192.168.10.0/24
    python subnet_calc.py 192.168.10.0/24 --dividir 4
    python subnet_calc.py 10.0.0.0/16 --hosts 500
"""
import argparse
import ipaddress
import math


def info_rede(rede: ipaddress.IPv4Network) -> dict:
    """Retorna as principais informações de uma rede IPv4."""
    hosts = list(rede.hosts()) if rede.prefixlen < 31 else list(rede)
    return {
        "Rede": str(rede.network_address),
        "Prefixo (CIDR)": f"/{rede.prefixlen}",
        "Máscara": str(rede.netmask),
        "Wildcard": str(rede.hostmask),
        "Broadcast": str(rede.broadcast_address),
        "Primeiro host": str(hosts[0]) if hosts else "-",
        "Último host": str(hosts[-1]) if hosts else "-",
        "Hosts utilizáveis": len(hosts),
        "Classe": classe_ip(rede.network_address),
        "Privada (RFC 1918)": "Sim" if rede.is_private else "Não",
    }


def classe_ip(ip: ipaddress.IPv4Address) -> str:
    """Classe do endereço no modelo classful (apenas referência histórica)."""
    primeiro_octeto = int(str(ip).split(".")[0])
    if primeiro_octeto < 128:
        return "A"
    if primeiro_octeto < 192:
        return "B"
    if primeiro_octeto < 224:
        return "C"
    if primeiro_octeto < 240:
        return "D (multicast)"
    return "E (reservada)"


def dividir_em(rede: ipaddress.IPv4Network, quantidade: int):
    """Divide a rede em pelo menos `quantidade` sub-redes de mesmo tamanho."""
    bits_extras = math.ceil(math.log2(quantidade))
    novo_prefixo = rede.prefixlen + bits_extras
    if novo_prefixo > 30:
        raise ValueError("Não é possível dividir tanto: sub-redes ficariam menores que /30.")
    return list(rede.subnets(new_prefix=novo_prefixo))


def prefixo_para_hosts(hosts: int) -> int:
    """Menor prefixo que comporta `hosts` endereços utilizáveis."""
    bits_host = math.ceil(math.log2(hosts + 2))  # +2: endereço de rede e broadcast
    return 32 - bits_host


def imprimir_tabela(dados: dict):
    largura = max(len(k) for k in dados)
    for chave, valor in dados.items():
        print(f"  {chave:<{largura}} : {valor}")


def main():
    parser = argparse.ArgumentParser(description="Calculadora de sub-redes IPv4")
    parser.add_argument("rede", help="Rede em notação CIDR, ex.: 192.168.0.0/24")
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--dividir", type=int, metavar="N",
                       help="Divide a rede em N sub-redes iguais")
    grupo.add_argument("--hosts", type=int, metavar="H",
                       help="Divide a rede em sub-redes que comportem H hosts cada")
    args = parser.parse_args()

    try:
        rede = ipaddress.IPv4Network(args.rede, strict=False)
    except ValueError as erro:
        parser.error(f"Endereço inválido: {erro}")

    print(f"\nInformações da rede {rede}:")
    imprimir_tabela(info_rede(rede))

    sub_redes = None
    if args.dividir:
        sub_redes = dividir_em(rede, args.dividir)
    elif args.hosts:
        novo_prefixo = prefixo_para_hosts(args.hosts)
        if novo_prefixo < rede.prefixlen:
            parser.error(f"A rede {rede} não comporta {args.hosts} hosts.")
        sub_redes = list(rede.subnets(new_prefix=novo_prefixo))

    if sub_redes:
        print(f"\n{len(sub_redes)} sub-redes /{sub_redes[0].prefixlen}:")
        print(f"  {'Sub-rede':<20}{'Primeiro host':<18}{'Último host':<18}{'Broadcast':<18}")
        for sub in sub_redes:
            i = info_rede(sub)
            print(f"  {str(sub):<20}{i['Primeiro host']:<18}{i['Último host']:<18}{i['Broadcast']:<18}")
    print()


if __name__ == "__main__":
    main()
