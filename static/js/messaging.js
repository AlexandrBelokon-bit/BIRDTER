const conversationPage = document.querySelector("[data-conversation-id]");

if (conversationPage) {
  const conversationId = conversationPage.dataset.conversationId;
  const currentUsername = conversationPage.dataset.currentUsername;
  const messageList = conversationPage.querySelector("[data-message-list]");
  const emptyState = conversationPage.querySelector("[data-conversation-empty]");
  const form = conversationPage.querySelector("[data-message-form]");
  const input = form.querySelector("[data-message-input]");
  const protocol = window.location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(
    `${protocol}://${window.location.host}/ws/messages/${conversationId}/`,
  );

  const appendMessage = (payload) => {
    if (emptyState) emptyState.remove();
    const bubble = document.createElement("article");
    bubble.className = `message-bubble ${
      payload.author.username === currentUsername ? "is-own" : ""
    }`;

    const text = document.createElement("p");
    text.textContent = payload.text;
    const time = document.createElement("time");
    time.textContent = new Date(payload.created_at).toLocaleTimeString("ru-RU", {
      hour: "2-digit",
      minute: "2-digit",
    });
    bubble.append(text, time);
    messageList.appendChild(bubble);
    messageList.scrollTop = messageList.scrollHeight;
  };

  socket.addEventListener("open", () => {
    form.addEventListener("submit", (event) => {
      if (socket.readyState !== WebSocket.OPEN) return;
      event.preventDefault();
      const text = input.value.trim();
      if (!text || text.length > 2000) return;
      socket.send(JSON.stringify({ text }));
      input.value = "";
      input.focus();
    });
  });

  socket.addEventListener("message", (event) => {
    const payload = JSON.parse(event.data);
    if (payload.type === "message") appendMessage(payload);
  });

  messageList.scrollTop = messageList.scrollHeight;
}
