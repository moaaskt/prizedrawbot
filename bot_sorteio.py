import os
import time
import random
import json
from playwright.sync_api import sync_playwright, Page

ARQUIVO_MEMORIA = "ja_comentados.txt"
ARQUIVO_CONFIG = "config.json"

def carregar_configuracao():
    if not os.path.exists(ARQUIVO_CONFIG):
        raise FileNotFoundError("Erro: O arquivo 'config.json' não foi encontrado!")
    with open(ARQUIVO_CONFIG, "r", encoding="utf-8") as f:
        return json.load(f)

def carregar_ja_comentados():
    if not os.path.exists(ARQUIVO_MEMORIA):
        return set()
    with open(ARQUIVO_MEMORIA, "r", encoding="utf-8") as f:
        return set(linha.strip() for linha in f.readlines() if linha.strip())

def salvar_no_historico(grupo):
    with open(ARQUIVO_MEMORIA, "a", encoding="utf-8") as f:
        for usuario in grupo:
            f.write(f"{usuario}\n")

def dividir_em_grupos(lista, tamanho_grupo=5):
    return [lista[i:i + tamanho_grupo] for i in range(0, len(lista), tamanho_grupo)]

def postar_comentario(page: Page, texto_bloco: str) -> bool:
    """
    Executa a automação de envio de um bloco de comentários no Instagram.
    
    Validações de Segurança e Resiliência:
    1. Escopo Restrito: Limita as buscas de clique estritamente dentro do <form> pai.
    2. Simulação Humana: Intervalos aleatórios de digitação por caractere.
    3. Detecção Ativa de Erros: Monitora alertas em 'div[role="dialog"]' e 'div[role="alert"]'.
    4. Validação do DOM: Garante que o input foi de fato limpo pela SPA do Instagram pós-envio.
    """
    try:
        seletor_textarea = (
            'textarea[aria-label*="comentário"], textarea[aria-label*="comment"], '
            'textarea[placeholder*="comentário"], textarea[placeholder*="comment"], textarea'
        )
        
        # 1. Localização e Foco na Caixa de Texto
        input_comentario = page.locator(seletor_textarea).first
        input_comentario.wait_for(state="visible", timeout=15000)
        
        input_comentario.click()
        input_comentario.fill("")
        
        # 2. Simulação de Digitação Humana
        print(f" > Digitando bloco...")
        for char in texto_bloco:
            input_comentario.type(char, delay=random.randint(60, 150))
            
        print(f" > Disparando envio...")
        
        # 3. Disparo do Envio (Ação Principal + Redundância no Formulário)
        input_comentario.focus()
        input_comentario.press("Enter")
        
        try:
            # Garante que a busca do botão 'Postar' ocorra APENAS dentro do <form> pai deste input
            form_pai = input_comentario.locator("xpath=ancestor::form")
            botao_postar = form_pai.locator('div[role="button"]:text-is("Postar"), button:text-is("Postar")').first
            
            if botao_postar.is_visible(timeout=2000):
                botao_postar.click()
        except Exception:
            # Se o Enter já disparou o envio, o botão somes e o fluxo prossegue
            pass
        
        # 4. Monitoramento e Validação Pós-Envio
        print(f" > Validando envio (aguardando limpeza do input e verificando erros)...")
        inicio_espera = time.time()
        timeout_max = 8.0
        
        while time.time() - inicio_espera < timeout_max:
            # A) Procura bloqueios/erros exclusivamente em popups e alertas ativos
            erros_popup = page.locator('div[role="dialog"], div[role="alert"]').locator(
                'text=/não foi possível|tente novamente|bloquead|action blocked|try again|limit/i'
            )
            
            for i in range(erros_popup.count()):
                if erros_popup.nth(i).is_visible():
                    print(" [!] Bloqueio real do Instagram detectado em popup/alerta.")
                    return False
            
            # B) Verifica se a SPA do Instagram limpou o conteúdo do textarea (confirmação de sucesso)
            valor_atual = input_comentario.input_value()
            if not valor_atual.strip():
                # Garante uma janela mínima de 3 segundos para dar tempo de eventuais alertas subirem na interface
                if time.time() - inicio_espera >= 3.0:
                    print(" [✓] Comentário confirmado e publicado com sucesso!")
                    return True
            
            time.sleep(0.5)
            
        print(" [✗] Falha: O campo de texto do comentário não foi limpo a tempo (envio recusado).")
        return False

    except Exception as e:
        print(f" [✗] Erro durante a automação deste lote: {e}")
        return False

def executar_processamento():
    config = carregar_configuracao()
    url_publicacao = config["url_publicacao"]
    chrome_cdp_url = config["chrome_cdp_url"]
    ids_oficiais = config["ids_oficiais"]

    usuarios_processados = carregar_ja_comentados()
    ids_pendentes = [u for u in ids_oficiais if u not in usuarios_processados]
    
    if not ids_pendentes:
        print("\n[!] TODOS os usuários já foram marcados.")
        return

    grupos = dividir_em_grupos(ids_pendentes, 5)
    total_grupos = len(grupos)
    
    print(f"--- MEMÓRIA ATIVADA ---")
    print(f"Já processados: {len(usuarios_processados)}")
    print(f"Restantes: {len(ids_pendentes)}")
    print(f"Serão processados {total_grupos} novos lotes.")
    print(f"-----------------------\n")
    
    with sync_playwright() as p:
        print(f" [!] Conectando ao Chrome via CDP em: {chrome_cdp_url}")
        try:
            browser = p.chromium.connect_over_cdp(chrome_cdp_url)
            context = browser.contexts[0]
            page = context.pages[0]
            
            page.goto(url_publicacao)
            
            print("\n========================================================")
            print("⚠️ ATENÇÃO DEV:")
            print("Verifique se a página carregou e você está logado.")
            print("Para pausar o bot, aperte Ctrl + C no terminal.")
            print("========================================================\n")
            
            input("Aperte ENTER para começar de onde parou...")
            
            for idx, grupo in enumerate(grupos):
                texto_formatado = " ".join([f"@{usuario}" for usuario in grupo])
                print(f"\n[Lote {idx + 1}/{total_grupos}] Preparando envio:")
                print(f" > Conteúdo: {texto_formatado}")
                
                sucesso = postar_comentario(page, texto_formatado)
                if sucesso:
                    print(f" [✓] Lote {idx + 1} enviado com sucesso. Salvando progresso...")
                    salvar_no_historico(grupo)
                else:
                    print(f" [!] Falha ao enviar o Lote {idx + 1}.")
                
                if idx < total_grupos - 1:
                    tempo_espera = random.randint(45, 90)
                    print(f" [!] Aguardando {tempo_espera} segundos antes do próximo lote...")
                    time.sleep(tempo_espera)
            print("\n--- PROCESSAMENTO CONCLUÍDO ---")
        except Exception as e:
            print(f"\n[ERRO CRÍTICO] {e}")

if __name__ == "__main__":
    executar_processamento()