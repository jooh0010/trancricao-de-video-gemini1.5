import subprocess
import pathlib
import math
import sys
import threading
import tempfile 
from tkinter import filedialog, messagebox

try:
    import customtkinter as ctk
    from pydub import AudioSegment
    from pydub.silence import detect_nonsilent
except ImportError as e:
    print(f"ERRO: A biblioteca 'customtkinter' ou 'pydub' não está instalada. Execute: pip install customtkinter pydub")
    sys.exit(1)

# --- Configurações de Caminho FFmpeg/FFprobe (Ajuste para Portable) ---
# Os binários são esperados na subpasta 'bin' dentro do diretório do script.
BASE_DIR = pathlib.Path(__file__).parent
FFMPEG_BIN = str(BASE_DIR / 'bin' / 'ffmpeg.exe')
FFPROBE_BIN = str(BASE_DIR / 'bin' / 'ffprobe.exe')

# Configura o pydub para usar os binários portáteis
AudioSegment.converter = FFMPEG_BIN
AudioSegment.ffprobe = FFPROBE_BIN

class VideoCutterApp(ctk.CTk):
    """Classe principal da aplicação CustomTkinter."""
    
    def __init__(self):
        super().__init__()

        # --- Configurações da Janela ---
        self.title("Cortador Inteligente de Vídeos (Desktop)")
        self.geometry("650x700")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1) 

        ctk.set_appearance_mode("System") 
        ctk.set_default_color_theme("blue") 
        
        # Variáveis de controle
        self.video_path_var = ctk.StringVar(value="")
        self.output_path_var = ctk.StringVar(value=str(BASE_DIR / "cortes_inteligentes"))
        self.is_processing = False
        self.log_text = None 
        self.ferramentas_ok = False 

        self._criar_widgets()
        self.ferramentas_ok = self.verificar_ferramentas() 

    def log_message(self, message, color="white"):
        """Adiciona uma mensagem ao Textbox de log."""
        
        if not self.log_text:
            print(f"[PRE-WIDGET LOG]: {message}")
            return

        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"{message}\n", color)
        self.log_text.see("end")
        self.log_text.configure(state="disabled") 

    def verificar_ferramentas(self):
        """Verifica se os executáveis estão na pasta ./bin e se são executáveis."""
        
        # 1. Checa a presença do arquivo
        if not pathlib.Path(FFMPEG_BIN).is_file() or not pathlib.Path(FFPROBE_BIN).is_file():
            msg = f"ERRO FATAL: FFmpeg ou FFprobe NÃO encontrados em:\n{BASE_DIR / 'bin'}.\nBaixe os binários e coloque-os nesta pasta."
            messagebox.showerror("Erro de Dependência (Caminho)", msg)
            self.after(100, lambda: self.log_message(msg, "red"))
            return False

        # 2. Tenta executar os binários para confirmar que o SO os encontra/executa
        try:
            subprocess.run([FFMPEG_BIN, '-version'], check=True, capture_output=True, timeout=5)
            subprocess.run([FFPROBE_BIN, '-version'], check=True, capture_output=True, timeout=5)
            
            self.after(100, lambda: self.log_message("Ferramentas FFmpeg/FFprobe Portátil verificadas com sucesso.", "green"))
            return True
        except subprocess.CalledProcessError as e:
            msg = f"ERRO FATAL: Falha na execução do FFmpeg/FFprobe. Código de erro: {e.returncode}. Mensagem: {e.stderr.decode('utf-8', errors='ignore')}"
            messagebox.showerror("Erro de Dependência (Execução)", msg)
            self.after(100, lambda: self.log_message(msg, "red"))
            return False
        except FileNotFoundError:
            msg = f"ERRO FATAL: O Sistema Operacional NÃO CONSEGUE ENCONTRAR/EXECUTAR os binários FFmpeg/FFprobe. (WinError 2).\nVerifique as permissões de execução."
            messagebox.showerror("Erro de Dependência (WinError 2)", msg)
            self.after(100, lambda: self.log_message(msg, "red"))
            return False
        except Exception as e:
            msg = f"ERRO inesperado ao verificar ferramentas: {e}"
            self.after(100, lambda: self.log_message(msg, "red"))
            return False

    def _criar_widgets(self):
        # Frame de entrada 
        input_frame = ctk.CTkFrame(self) 
        input_frame.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")
        input_frame.grid_columnconfigure(1, weight=1) 

        # 1. Caminho do Vídeo
        ctk.CTkLabel(input_frame, text="1. Arquivo de Vídeo:").grid(row=0, column=0, padx=10, pady=5, sticky="w")
        self.video_entry = ctk.CTkEntry(input_frame, textvariable=self.video_path_var, width=400)
        self.video_entry.grid(row=0, column=1, padx=10, pady=5, sticky="ew")
        ctk.CTkButton(input_frame, text="Buscar", command=self.selecionar_video).grid(row=0, column=2, padx=10, pady=5)
        
        # 2. Duração Alvo (Rádio Buttons)
        radio_frame = ctk.CTkFrame(input_frame)
        radio_frame.grid(row=1, column=0, columnspan=3, padx=10, pady=10, sticky="w")
        ctk.CTkLabel(radio_frame, text="2. Duração ALVO (Média) do Corte:").grid(row=0, column=0, columnspan=5, padx=5, pady=5, sticky="w")

        self.duration_var = ctk.DoubleVar(value=20.0) 
        self.duration_entries = {}
        options = [5.0, 10.0, 20.0, -1.0] 

        for i, val in enumerate(options):
            text = f"{val:.0f} minutos" if val > 0 else "Personalizado (Minutos)"
            if val == 20.0: text += " (Ideal para Aulas)"
            
            rb = ctk.CTkRadioButton(radio_frame, text=text, variable=self.duration_var, value=val, command=self.toggle_custom_entry)
            rb.grid(row=1, column=i, padx=10, pady=5, sticky="w")
            
            if val == -1.0:
                self.custom_entry = ctk.CTkEntry(radio_frame, placeholder_text="Digite em minutos (ex: 22.5)", width=150, state="disabled")
                self.custom_entry.grid(row=1, column=len(options), padx=10, pady=5, sticky="w")
                self.custom_entry_label = ctk.CTkLabel(radio_frame, text="Duração:")
                self.custom_entry_label.grid(row=1, column=len(options) -1, padx=(5, 0), sticky="e")
                self.custom_entry_label.configure(text_color="gray") 

        # 3. Pasta de Destino
        ctk.CTkLabel(input_frame, text="4. Pasta de Destino:").grid(row=2, column=0, padx=10, pady=5, sticky="w")
        self.output_entry = ctk.CTkEntry(input_frame, textvariable=self.output_path_var, width=400)
        self.output_entry.grid(row=2, column=1, padx=10, pady=5, sticky="ew")
        ctk.CTkButton(input_frame, text="Buscar", command=self.selecionar_pasta_destino).grid(row=2, column=2, padx=10, pady=5)

        # --- Botão Iniciar ---
        self.start_button = ctk.CTkButton(self, text="3. INICIAR CORTE INTELIGENTE", command=self.iniciar_corte, height=40)
        self.start_button.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        
        # --- Log/Progresso ---
        ctk.CTkLabel(self, text="Log de Progresso (Busca por Silêncio Ativa):", anchor="w").grid(row=2, column=0, padx=20, pady=(10, 0), sticky="w")
        self.log_text = ctk.CTkTextbox(self, height=300, wrap="word", font=("Consolas", 11))
        self.log_text.grid(row=3, column=0, padx=20, pady=(0, 20), sticky="nsew")

    def toggle_custom_entry(self):
        """Alterna o estado do campo de entrada personalizado."""
        is_custom = self.duration_var.get() == -1.0
        state = "normal" if is_custom else "disabled"
        color = "white" if is_custom else "gray"
        self.custom_entry.configure(state=state)
        self.custom_entry_label.configure(text_color=color)

    def selecionar_video(self):
        file_path = filedialog.askopenfilename(title="Selecione o arquivo de vídeo", filetypes=(("Arquivos de Vídeo", "*.mp4 *.mov *.avi *.mkv"), ("Todos os arquivos", "*.*")))
        if file_path: self.video_path_var.set(file_path)

    def selecionar_pasta_destino(self):
        folder_path = filedialog.askdirectory(title="Selecione a pasta de destino")
        if folder_path: self.output_path_var.set(folder_path)

    def iniciar_corte(self):
        # Verifica o status da ferramenta antes de iniciar o processamento
        if not self.ferramentas_ok:
            self.ferramentas_ok = self.verificar_ferramentas() 
            if not self.ferramentas_ok:
                messagebox.showerror("Erro Crítico", "FFmpeg/FFprobe não foram verificados. O processamento foi cancelado.")
                return
        
        if self.is_processing:
            messagebox.showinfo("Aguarde", "O processamento já está em andamento.")
            return

        video_path_str = self.video_path_var.get()
        output_path_str = self.output_path_var.get()
        duracao_segmento_min = self.duration_var.get()

        if duracao_segmento_min == -1.0:
            try:
                duracao_min_str = self.custom_entry.get()
                duracao_segmento_min = float(duracao_min_str)
                if duracao_segmento_min <= 0: raise ValueError
            except ValueError:
                messagebox.showerror("Erro de Entrada", "Duração personalizada inválida. Use um número positivo.")
                return

        if not video_path_str or not output_path_str:
            messagebox.showerror("Erro de Entrada", "Caminho do vídeo e da pasta de destino são obrigatórios.")
            return

        caminho_video = pathlib.Path(video_path_str)
        pasta_destino = pathlib.Path(output_path_str)
        
        if not caminho_video.is_file():
            messagebox.showerror("Erro de Arquivo", f"Arquivo de vídeo não encontrado: {caminho_video}")
            return
            
        self.log_text.delete("1.0", "end")
        self.log_message("Iniciando processo de corte inteligente...", "blue")
        
        self.is_processing = True
        self._toggle_ui_state()
        
        threading.Thread(
            target=self._processar_corte_thread,
            args=(caminho_video, duracao_segmento_min, pasta_destino),
            daemon=True
        ).start()

    def _toggle_ui_state(self):
        # ... (Alterna o estado da interface)
        state = "disabled" if self.is_processing else "normal"
        self.video_entry.configure(state=state)
        self.output_entry.configure(state=state)
        
        if self.duration_var.get() == -1.0:
            custom_state = state
        else:
            custom_state = "disabled"
            
        if hasattr(self, 'custom_entry'):
            self.custom_entry.configure(state=custom_state)
        
        button_text = "PROCESSANDO..." if self.is_processing else "3. INICIAR CORTE INTELIGENTE"
        self.start_button.configure(text=button_text, state=state)
        for child in self.winfo_children():
            if isinstance(child, ctk.CTkFrame):
                for grandchild in child.winfo_children():
                    if isinstance(grandchild, ctk.CTkRadioButton):
                        grandchild.configure(state=state)


    def _processar_corte_thread(self, caminho_video: pathlib.Path, duracao_segmento_min: float, pasta_destino: pathlib.Path):
        # ... (Execução principal na thread)
        try:
            pasta_destino.mkdir(parents=True, exist_ok=True)
            self.log_message(f"-> Pasta de destino: {pasta_destino.resolve()}")
            
            duracao_total_seg = self._obter_duracao_video(caminho_video)
            
            if duracao_total_seg is None: raise Exception("Não foi possível determinar a duração do vídeo.")
            
            self._executar_cortes_inteligentes(caminho_video, duracao_segmento_min, pasta_destino, duracao_total_seg)

        except Exception as e:
            self.log_message(f"\n[ERRO CRÍTICO] O processamento falhou: {e}", "red")
        finally:
            self.is_processing = False
            self.after(0, self._toggle_ui_state) 
            
            if self.log_text and 'SUCESSO' in self.log_text.get('end-2l', 'end'):
                 self.after(0, lambda: messagebox.showinfo("Concluído", f"Corte de vídeos finalizado com sucesso! Arquivos salvos em: {pasta_destino.name}"))
            else:
                 self.after(0, lambda: messagebox.showerror("Falha", "O processamento foi interrompido ou falhou."))


    def _obter_duracao_video(self, caminho_video: pathlib.Path) -> float | None:
        """Usa FFprobe para extrair a duração total do vídeo, logando na GUI."""
        self.log_message("-> Detectando duração total do vídeo...")
        
        comando = [FFPROBE_BIN, '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', str(caminho_video)]
        
        try:
            resultado = subprocess.run(comando, check=True, capture_output=True, text=True)
            duracao_segundos = float(resultado.stdout.strip())
            self.log_message(f"-> Duração total detectada: {duracao_segundos:.2f} segundos.")
            return duracao_segundos
            
        except Exception as e:
            self.log_message(f"[ERRO] Falha FFprobe na duração. Detalhes: {e}", "red")
            return None
    
    def _executar_cortes_inteligentes(self, caminho_video: pathlib.Path, duracao_segmento_min: float, pasta_destino: pathlib.Path, duracao_total_seg: float):
        """Executa o corte usando a lista de tempos de corte inteligentes, APENAS no segmento de fala."""
        
        self.log_message("\n-> [ÁUDIO] Extraindo áudio para análise de silêncio...", "orange")
        
        # Parâmetros de análise de áudio/busca
        MIN_SILENCE_LEN = 500  # 500ms de silêncio para ser considerado 'silêncio'
        SILENCE_THRESHOLD = -40 # Limite em dBFS
        DURACAO_IDEAL_MS = int(duracao_segmento_min * 60 * 1000)
        JANELA_BUSCA_MS = int(2 * 60 * 1000) 
        
        # O silêncio será detectado por no mínimo 500ms, mas o corte inteligente não será afetado
        
        temp_audio_file = None
        audio = None
        try:
            # 1. Extração de Áudio Isolada (Solução WinError 2)
            temp_dir = pathlib.Path(tempfile.gettempdir())
            temp_audio_file = temp_dir / f"temp_audio_{caminho_video.stem}.wav"
            
            comando_extracao = [
                FFMPEG_BIN, '-y', '-i', str(caminho_video), 
                '-vn', '-acodec', 'pcm_s16le', '-ar', '44100', '-ac', '2', 
                str(temp_audio_file)
            ]
            
            subprocess.run(comando_extracao, check=True, capture_output=True, timeout=300) 
            self.log_message("-> Áudio extraído com sucesso para arquivo temporário. Analisando...")
            
            # 2. Carrega o áudio usando o Pydub a partir do arquivo WAV
            audio = AudioSegment.from_wav(temp_audio_file)

        except Exception as e:
            self.log_message(f"[ERRO ÁUDIO] Falha ao carregar/analisar áudio: {e}. Verifique as permissões.", "red")
            return False
        finally:
            if temp_audio_file and temp_audio_file.exists():
                temp_audio_file.unlink() # Limpa o arquivo temporário

        # 3. Detecta Chunks de Áudio Não-Silenciosos (FALA)
        # Retorna uma lista de tuplas [(start_ms, end_ms), ...]
        nonsilent_chunks = detect_nonsilent(audio, min_silence_len=MIN_SILENCE_LEN, silence_thresh=SILENCE_THRESHOLD, seek_step=1)
        
        if not nonsilent_chunks:
            self.log_message("[AVISO] Não foi detectada nenhuma fala no vídeo. Processamento cancelado.", "yellow")
            return True 
        
        # 4. Define o Intervalo de Processamento (Cortando o Silêncio Inicial e Final)
        
        # Ponto de início: O início do PRIMEIRO chunk de fala detectado
        primeiro_inicio_fala = nonsilent_chunks[0][0] 
        # Ponto de fim: O final do ÚLTIMO chunk de fala detectado
        ultimo_fim_fala = nonsilent_chunks[-1][1] 
        
        # Se for um vídeo com apenas silêncio excessivo, e a fala for muito curta, pode ser o caso, mas vamos confiar na detecção do pydub
        if ultimo_fim_fala <= primeiro_inicio_fala:
            self.log_message("[AVISO] Intervalo de fala inválido. Processamento cancelado.", "yellow")
            return True

        self.log_message(f"-> [AJUSTE INICIAL] O silêncio inicial (até {primeiro_inicio_fala/1000:.2f}s) foi ignorado.")
        self.log_message(f"-> [AJUSTE FINAL] O silêncio final (a partir de {ultimo_fim_fala/1000:.2f}s) será ignorado.")

        # 5. Aplica a Lógica de Corte Inteligente no Intervalo de FALA
        
        # O ponto de corte inicial é o início da fala.
        tempos_corte_ms = [primeiro_inicio_fala]
        proximo_alvo_ms = primeiro_inicio_fala + DURACAO_IDEAL_MS
        
        # O loop deve ir até o final da ÚLTIMA FALA
        while proximo_alvo_ms < ultimo_fim_fala:
            
            janela_inicio = max(primeiro_inicio_fala, proximo_alvo_ms - JANELA_BUSCA_MS)
            janela_fim = min(ultimo_fim_fala, proximo_alvo_ms + JANELA_BUSCA_MS)
            
            melhor_ponto_corte = -1
            menor_distancia = float('inf')
            
            # Percorre os pontos de silêncio para encontrar o ponto mais próximo do alvo dentro da janela
            # NOTA: O pydub.silence.detect_nonsilent retorna pontos de FALA.
            # O ponto de silêncio é a **quebra** entre os chunks de fala.
            
            # Cria uma lista de "pontos de silêncio potenciais" que são os inícios e fins de cada chunk
            pontos_silencio_potenciais = sorted(list({0, ultimo_fim_fala} | {chunk[0] for chunk in nonsilent_chunks} | {chunk[1] for chunk in nonsilent_chunks}))
            
            # Filtra os pontos que estão dentro da janela de busca
            for ponto in pontos_silencio_potenciais:
                # O ponto deve ser um "buraco" (fim de um chunk, início de outro) OU o final de um chunk seguido de um longo silêncio.
                # Simplificamos verificando se está perto do alvo e não no meio de um chunk.
                
                # Para simplificar, vamos usar apenas os FINAIS de cada chunk de fala como candidatos a ponto de corte (que é o início do silêncio)
                is_gap_start = ponto in [chunk[1] for chunk in nonsilent_chunks[:-1]] # Ignora o último, pois ele é o ultimo_fim_fala
                
                # Se for um ponto de silêncio potencial e estiver na janela de busca
                if (ponto in [chunk[1] for chunk in nonsilent_chunks]) and (janela_inicio <= ponto <= janela_fim):
                    # Verifica se o ponto está fora de qualquer segmento de fala que ainda não foi cortado
                    if ponto > tempos_corte_ms[-1]:
                        distancia = abs(ponto - proximo_alvo_ms)
                        
                        if distancia < menor_distancia:
                            menor_distancia = distancia
                            melhor_ponto_corte = ponto
            
            # Se não encontrou um silêncio perto (buraco), usa o corte bruto
            if melhor_ponto_corte != -1:
                tempos_corte_ms.append(melhor_ponto_corte)
                proximo_alvo_ms = melhor_ponto_corte + DURACAO_IDEAL_MS
            else:
                self.log_message(f"[AVISO] Não foi encontrado silêncio em +- 2min do alvo em {proximo_alvo_ms/1000:.1f}s. Usando corte bruto.", "yellow")
                tempos_corte_ms.append(proximo_alvo_ms)
                proximo_alvo_ms += DURACAO_IDEAL_MS

        # Adiciona o final da última fala como o último ponto de corte, se ainda não foi incluído
        if ultimo_fim_fala not in tempos_corte_ms:
            tempos_corte_ms.append(ultimo_fim_fala)

        # 6. Processa os Cortes de FALA (do Início Ajustado ao Fim Ajustado)
        tempos_corte_ms = sorted(list(set(tempos_corte_ms)))
        
        # Filtra quaisquer pontos antes do início real da fala ou após o fim real
        tempos_corte_ms = [t for t in tempos_corte_ms if primeiro_inicio_fala <= t <= ultimo_fim_fala]

        if not tempos_corte_ms or tempos_corte_ms[0] != primeiro_inicio_fala:
             tempos_corte_ms.insert(0, primeiro_inicio_fala)
        if tempos_corte_ms[-1] != ultimo_fim_fala:
             tempos_corte_ms.append(ultimo_fim_fala)


        num_cortes_fala = len(tempos_corte_ms) - 1
        self.log_message(f"\n--- [CORTE FFmpeg] Serão realizados {num_cortes_fala} cortes de FALA inteligentes ---", "blue")
        
        corte_fala_contador = 0
        for i in range(num_cortes_fala):
            tempo_inicio_ms = tempos_corte_ms[i]
            tempo_fim_ms = tempos_corte_ms[i+1]
            
            if tempo_fim_ms > tempo_inicio_ms: 
                corte_fala_contador += 1
                self._realizar_corte_ffmpeg(caminho_video, pasta_destino, tempo_inicio_ms, tempo_fim_ms, 
                                            f"corte_inteligente_{corte_fala_contador:03d}", is_speech=True)
        
        self.log_message(f"\n--- Processamento concluído. {corte_fala_contador} vídeos de FALA salvos, ignorando silêncio inicial e final. ---", "green")
        return True 

    def _realizar_corte_ffmpeg(self, caminho_video: pathlib.Path, pasta_destino: pathlib.Path, tempo_inicio_ms: int, tempo_fim_ms: int, nome_base: str, is_speech: bool):
        """Função auxiliar para executar o comando FFmpeg para um único corte."""
        
        tempo_inicio_seg = tempo_inicio_ms / 1000.0
        duracao_corte_seg = (tempo_fim_ms - tempo_inicio_ms) / 1000.0
        
        extensao = caminho_video.suffix 
        nome_saida = f"{nome_base}{extensao}"
        caminho_saida = pasta_destino / nome_saida
        tempo_inicio_formatado = f"{tempo_inicio_seg:.3f}"
        
        tipo_corte = "FALA" if is_speech else "SILÊNCIO"
        log_color = "cyan" if is_speech else "yellow"

        self.log_message(f"[{tipo_corte}] Corte de {tempo_inicio_formatado}s. Duração: {duracao_corte_seg:.2f}s -> {nome_saida}", log_color)

        # O comando é apenas para cortes de FALA, já que a lógica de silêncio foi simplificada para ignorar.
        comando = [FFMPEG_BIN, '-y', '-ss', tempo_inicio_formatado, '-i', str(caminho_video), '-t', f"{duracao_corte_seg:.3f}", '-c', 'copy', str(caminho_saida)]
        
        try:
            subprocess.run(comando, check=True, capture_output=True)
            self.log_message(f"-> [SUCESSO {tipo_corte}] Corte concluído.", "green" if is_speech else "yellow")
        except subprocess.CalledProcessError as e:
            self.log_message(f"[ERRO FATAL NO CORTE {tipo_corte}] Falha FFmpeg: {e.stderr.decode('utf-8').strip()}", "red")
            raise 


if __name__ == "__main__":
    app = VideoCutterApp()
    app.mainloop()