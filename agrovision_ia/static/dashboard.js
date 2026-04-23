const chatHistory = [];

function setChatStatus(message, state = "") {
    const status = document.getElementById("chat-status");
    status.textContent = message;
    status.classList.remove("is-busy", "is-error");

    if (state) {
        status.classList.add(state);
    }
}

async function sendQuestion() {
    const questionField = document.getElementById("chat-question");
    const sendButton = document.getElementById("chat-send-button");
    const responseBox = document.getElementById("chat-response");
    const message = questionField.value.trim();

    if (!message) {
        setChatStatus("Digite uma pergunta antes de consultar o agente.", "is-error");
        return;
    }

    sendButton.disabled = true;
    responseBox.textContent = "";
    setChatStatus("Consultando o agente local via Ollama...", "is-busy");

    try {
        const httpResponse = await fetch("/api/chat/stream", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                message,
                history: chatHistory,
            }),
        });

        if (!httpResponse.ok) {
            const errorData = await httpResponse.json().catch(() => ({}));
            throw new Error(errorData.message || "Nao foi possivel consultar o agente.");
        }

        if (!httpResponse.body) {
            throw new Error("O navegador nao disponibilizou o stream da resposta.");
        }

        const reader = httpResponse.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        let finalAnswer = "";

        while (true) {
            const { value, done } = await reader.read();
            if (done) {
                break;
            }

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split("\n");
            buffer = lines.pop() || "";

            for (const line of lines) {
                if (!line.trim()) {
                    continue;
                }

                const payload = JSON.parse(line);

                if (payload.type === "token") {
                    finalAnswer += payload.content || "";
                    responseBox.textContent = finalAnswer;
                }

                if (payload.type === "done") {
                    finalAnswer = payload.answer || finalAnswer;
                    responseBox.textContent = finalAnswer;
                    setChatStatus(
                        `Resposta concluida por ${payload.agent} em ${payload.elapsed_seconds}s.`
                    );
                }

                if (payload.type === "error") {
                    throw new Error(payload.error || "Falha ao consultar o Ollama.");
                }
            }
        }

        if (!finalAnswer.trim()) {
            throw new Error("O agente nao retornou conteudo.");
        }

        chatHistory.push(
            { role: "user", content: message },
            { role: "assistant", content: finalAnswer }
        );

        if (chatHistory.length > 8) {
            chatHistory.splice(0, chatHistory.length - 8);
        }

        questionField.value = "";
    } catch (error) {
        responseBox.textContent = error.message;
        setChatStatus("Erro ao consultar o agente local.", "is-error");
    } finally {
        sendButton.disabled = false;
    }
}

document.addEventListener("DOMContentLoaded", () => {
    const questionField = document.getElementById("chat-question");

    questionField.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            sendQuestion();
        }
    });
});

window.sendQuestion = sendQuestion;
