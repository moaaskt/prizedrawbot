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
    try:
        seletor_textarea = (
            'textarea[aria-label*="comentário"], textarea[aria-label*="comment"], '
            'textarea[placeholder*="comentário"], textarea[placeholder*="comment"], textarea'
        )
        input_comentario = page.locator(seletor_textarea).first
        input_comentario.wait_for(state="visible", timeout=15000)
        
        input_comentario.click()
        input_comentario.fill("")
        
        print(f" > Digitando bloco...")
        for char in texto_bloco:
            input_comentario.type(char, delay=random.randint(60, 150))
            
        print(f" > Disparando envio...")
        input_comentario.press("Enter")
        
        seletor_postar = (
            'button[type="submit"]'
            ', div[role="button"]:has-text("Postar")'
            ', div[role="button"]:has-text("Publicar")'
            ', div[role="button"]:has-text("Post")'
            ', button:has-text("Postar")'
            ', button:has-text("Publicar")'
            ', button:has-text("Post")'
        )
        try:
            botao = page.locator(seletor_postar).first
            if botao.is_visible(timeout=2000):
                botao.click()
        except:
            pass
        
        # --- VERIFICAÇÃO ATIVA PÓS-ENVIO (Prevenção de Falso Positivo) ---
        print(" > Validando envio (aguardando limpeza do input e verificando erros)...")
        limite_tempo = 8.0  # Tempo limite em segundos
        intervalo = 0.5
        tempo_decorrido = 0.0
        sucesso_envio = False
        
        # Padrões textuais de erro e bloqueio do Instagram
        padroes_erro = [
            "não foi possível", "tente novamente", "erro", "could not", "try again",
            "bloqueada", "bloqueado", "action blocked", "limite", "limit", "spam",
            "reportar um problema", "report a problem"
        ]
        
        while tempo_decorrido < limite_tempo:
            # 1. Verifica se há erros na tela
            for padrao in padroes_erro:
                localizador_erro = page.locator(f"text=/{padrao}/i")
                count = localizador_erro.count()
                for i in range(count):
                    el = localizador_erro.nth(i)
                    if el.is_visible():
                        texto_erro = el.inner_text().replace('\n', ' ').strip()
                        print(f" [✗] Erro detectado na interface: '{texto_erro}'")
                        return False
            
            # 2. Verifica se a caixa de texto foi limpa (indicativo de envio bem-sucedido)
            conteudo_atual = input_comentario.input_value()
            if conteudo_atual.strip() == "":
                # Se limpou, aguardamos pelo menos 3 segundos totais para dar tempo de algum toast aparecer
                if tempo_decorrido >= 3.0:
                    sucesso_envio = True
                    break
            
            time.sleep(intervalo)
            tempo_decorrido += intervalo
            
        if not sucesso_envio:
            conteudo_final = input_comentario.input_value()
            if conteudo_final.strip() != "":
                print(" [✗] Falha: O campo de texto do comentário ainda contém caracteres (não foi enviado).")
            else:
                print(" [✗] Falha: Tempo limite esgotado sem confirmação de limpeza da caixa de texto.")
            return False
            
        # Adiciona um pequeno delay de segurança aleatório pós-sucesso
        delay_extra = random.uniform(1.0, 2.0)
        time.sleep(delay_extra)
        return True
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