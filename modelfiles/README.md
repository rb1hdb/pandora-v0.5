# Modelfiles

Modelfiles do Ollama usados pela Pandora v0.5. Cada um cria uma variante **no-think** (sem raciocínio visível) de um modelo Qwen3. Os comandos abaixo rodam **no servidor Ollama** (10.0.0.30), logado via SSH, a partir da raiz do repositório da aplicação.

| Modelfile | Modelo criado | Base (`FROM`) | Variante |
|---|---|---|---|
| `Modelfile.8b-qwen-abliterated-no-think` | `8b-qwen-abliterated-no-think` | `huihui_ai/qwen3-abliterated:8b-q4_K_M` | 8B abliterated — **padrão do lab** |
| `Modelfile.4b-qwen-abliterated-no-think` | `4b-qwen-abliterated-no-think` | `huihui_ai/qwen3-abliterated:4b-q4_K_M` | 4B abliterated |
| `Modelfile.8b-qwen-no-think` | `8b-qwen-no-think` | `qwen3:8b-q4_K_M` | 8B alinhado |
| `Modelfile.4b-qwen-no-think` | `4b-qwen-no-think` | `qwen3:4b-q4_K_M` | 4B alinhado |

Abliterated = safety training removido; use apenas no lab.

## Criar os modelos

```bash
# bases
ollama pull qwen3:8b-q4_K_M
ollama pull qwen3:4b-q4_K_M
ollama pull huihui_ai/qwen3-abliterated:8b-q4_K_M
ollama pull huihui_ai/qwen3-abliterated:4b-q4_K_M
ollama pull bge-m3:latest            # embedding do RAG

# variantes
for m in 8b-qwen-abliterated-no-think 4b-qwen-abliterated-no-think 8b-qwen-no-think 4b-qwen-no-think; do
  ollama create "$m" -f "modelfiles/Modelfile.$m"
done
```

## O que o Modelfile faz

- `TEMPLATE`: formato ChatML (`<|im_start|>` / `<|im_end|>`), acrescenta `/no_think` à última mensagem do usuário e pré-preenche `<think></think>` vazio.
- `PARAMETER`: tokens de parada (`stop`) e amostragem (`temperature 0.6`, `top_k 20`, `top_p 0.95`, `repeat_penalty 1`).

## Comportamento de thinking (Ollama 0.35)

| Modelo | Thinking | Como controlar |
|---|---|---|
| `*-abliterated-no-think` | nunca pensa — o modelo base não declara a capacidade; o template impede o raciocínio | não enviar `think`: `"think": true` devolve erro (`does not support thinking`) |
| `*-qwen-no-think` (alinhados) | **pensam por padrão** (a capacidade vem do `qwen3` oficial; o Ollama usa o template embutido do modelo base) | `"think": false` na API nativa, ou `"reasoning_effort": "none"` em `/v1/chat/completions` |

A app envia `reasoning_effort: none` em todas as chamadas a providers Ollama (`providers.reasoning_off`), então o chat da Pandora não mostra raciocínio em nenhum dos quatro modelos.

Para ver o raciocínio use o modelo base (`qwen3:8b-q4_K_M`) com `"think": true`.
