# Cortador Inteligente de Vídeos

Este é um aplicativo de desktop desenvolvido em Python com `customtkinter` que permite cortar vídeos de forma inteligente com base na detecção de silêncio. A ferramenta é ideal para processar videoaulas, palestras ou qualquer conteúdo longo onde as pausas podem ser removidas para criar clipes mais curtos e dinâmicos.

## Funcionalidades

- **Interface Gráfica Amigável:** Uma interface simples e intuitiva construída com `customtkinter`.
- **Detecção de Silêncio:** Utiliza a biblioteca `pydub` para analisar o áudio do vídeo e identificar os pontos de silêncio.
- **Corte Inteligente:** Com base na duração alvo definida pelo usuário, o aplicativo busca os melhores pontos de corte próximos a momentos de silêncio, evitando cortes abruptos no meio de uma fala.
- **Processamento em Lote:** Gera múltiplos clipes a partir de um único vídeo de origem.
- **Portátil:** Inclui os binários `ffmpeg` e `ffprobe`, não exigindo que o usuário os instale separadamente no sistema.

## Requisitos

- Python 3.x
- Bibliotecas Python:
  - `customtkinter`
  - `pydub`

Você pode instalar as dependências com o seguinte comando:
```bash
pip install customtkinter pydub
```

## Como Usar

1.  **Clone ou baixe este repositório.**
2.  **Instale as dependências** listadas acima.
3.  **Execute o script `CortesVideosAcc.py`:**
    ```bash
    python CortesVideosAcc.py
    ```
4.  **Na interface do aplicativo:**
    1.  **Selecione o arquivo de vídeo** que deseja processar.
    2.  **Escolha a duração alvo** para os clipes (em minutos). Você pode escolher uma das opções predefinidas ou uma duração personalizada.
    3.  **Selecione a pasta de destino** onde os clipes cortados serão salvos.
    4.  **Clique em "INICIAR CORTE INTELIGENTE"**.
5.  **Aguarde o processamento.** O log na janela principal mostrará o progresso da análise de áudio e dos cortes.
6.  **Pronto!** Os vídeos cortados estarão na pasta de destino que você selecionou.

## Estrutura do Projeto

```
.
├── CortesVideosAcc.py      # O script principal da aplicação
├── bin/
│   ├── ffmpeg.exe          # Binário do FFmpeg para processamento de vídeo
│   └── ffprobe.exe         # Binário do FFprobe para análise de vídeo
└── cortes_inteligentes/    # Pasta padrão de saída dos vídeos cortados
```

## Licença

Este projeto é de código aberto. Sinta-se à vontade para usar, modificar e distribuir.
