# Network Toolkit

Ferramentas de linha de comando em Python para tarefas básicas de redes IPv4,
desenvolvidas para praticar os conteúdos de Fundamentos de Redes
(Engenharia de Redes de Comunicação, UnB) e da certificação Cisco CCST Networking.

Usa só a biblioteca padrão do Python 3.9+, sem dependências externas.

## Ferramentas

### 1. Calculadora de sub-redes (`subnet_calc.py`)

Calcula endereço de rede, máscara, wildcard, broadcast, faixa de hosts e
quantidade de hosts utilizáveis. Também divide uma rede em sub-redes.

```bash
python subnet_calc.py 192.168.10.0/24
python subnet_calc.py 192.168.10.0/24 --dividir 4     # 4 sub-redes iguais
python subnet_calc.py 10.0.0.0/16 --hosts 500         # sub-redes com 500 hosts cada
```

Exemplo de saída:

```
Informações da rede 192.168.10.0/24:
  Rede               : 192.168.10.0
  Prefixo (CIDR)     : /24
  Máscara            : 255.255.255.0
  Wildcard           : 0.0.0.255
  Broadcast          : 192.168.10.255
  Primeiro host      : 192.168.10.1
  Último host        : 192.168.10.254
  Hosts utilizáveis  : 254
  Classe             : C
  Privada (RFC 1918) : Sim
```

### 2. Scanner de rede local (`scanner.py`)

- Descobre hosts ativos com **ICMP Echo (ping)**, em paralelo.
- Verifica portas **TCP** comuns (SSH, HTTP, HTTPS, SMB, RDP…) tentando o handshake de 3 vias.
- Resolve o nome dos hosts por **DNS reverso (PTR)**.

```bash
python scanner.py 192.168.0.0/24
python scanner.py 192.168.0.0/24 --portas 22,80,443
python scanner.py 192.168.0.1 --sem-ping
```

> ⚠️ Use apenas na sua própria rede ou com autorização.

## Conceitos aplicados

- Endereçamento IPv4, CIDR, máscaras e sub-redes (VLSM)
- Camada 3 (ICMP) e camada 4 (TCP, portas, handshake)
- DNS e resolução reversa
- Programação concorrente com `ThreadPoolExecutor`

## Próximos passos

- [ ] Suporte a IPv6
- [ ] Exportar resultados do scanner em CSV
- [ ] Identificar fabricante pelo endereço MAC (tabela ARP)
