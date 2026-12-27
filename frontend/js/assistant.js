'use strict';

const assistantDialog = document.querySelector('#assistant-dialog');
const assistantForm = document.querySelector('#assistant-form');
const assistantOutput = document.querySelector('#assistant-output');
const assistantStatus = document.querySelector('#assistant-status');
const assistantCopy = document.querySelector('#assistant-copy');
const chat = document.querySelector('#assistant-chat');
const workspace = document.querySelector('#assistant-workspace');
const chatMode = document.querySelector('#assistant-chat-mode');
const briefMode = document.querySelector('#assistant-brief-mode');
const chatInput = document.querySelector('#assistant-chat-input');
const messages = document.querySelector('#assistant-messages');

function showAssistantMode(mode) {
  const isChat = mode === 'chat';
  chat.hidden = !isChat;
  workspace.hidden = isChat;
  chatMode.classList.toggle('active', isChat);
  briefMode.classList.toggle('active', !isChat);
  chatMode.setAttribute('aria-pressed', String(isChat));
  briefMode.setAttribute('aria-pressed', String(!isChat));
  assistantDialog.scrollTop = 0;
  (isChat ? chatInput : document.querySelector('#assistant-objective')).focus({ preventScroll: true });
}

document.querySelector('#assistant-button').addEventListener('click', () => {
  assistantDialog.showModal();
  showAssistantMode('chat');
});

document.querySelector('#close-assistant').addEventListener('click', () => assistantDialog.close());
chatMode.addEventListener('click', () => showAssistantMode('chat'));
briefMode.addEventListener('click', () => showAssistantMode('brief'));

document.querySelectorAll('[data-assistant-prompt]').forEach(button => {
  button.addEventListener('click', () => {
    chatInput.value = button.dataset.assistantPrompt;
    chatInput.setCustomValidity('');
    chatInput.focus();
  });
});

document.querySelector('#assistant-chat-form').addEventListener('submit', event => {
  event.preventDefault();
  const content = chatInput.value.trim();
  if (!content) {
    chatInput.setCustomValidity('Saisissez un message.');
    chatInput.reportValidity();
    return;
  }
  const message = document.createElement('div');
  message.className = 'assistant-message assistant-message-user';
  const author = document.createElement('strong');
  author.textContent = 'Vous';
  const text = document.createElement('p');
  text.textContent = content;
  message.append(author, text);
  messages.append(message);
  chatInput.value = '';
  messages.scrollTop = messages.scrollHeight;
  chatInput.focus();
});

chatInput.addEventListener('input', () => chatInput.setCustomValidity(''));
document.querySelector('#assistant-chat-clear').addEventListener('click', () => {
  messages.querySelectorAll('.assistant-message-user').forEach(message => message.remove());
  chatInput.value = '';
  chatInput.setCustomValidity('');
  chatInput.focus();
});

assistantForm.addEventListener('submit', event => {
  event.preventDefault();
  if (!assistantForm.reportValidity()) return;

  const fields = Object.fromEntries(new FormData(assistantForm));
  try {
    assistantOutput.textContent = AgentAssistantCore.buildBrief(fields);
    assistantOutput.hidden = false;
    document.querySelector('#assistant-empty').hidden = true;
    assistantCopy.disabled = false;
    assistantStatus.textContent = 'Brief préparé dans ce navigateur. Aucune donnée n’a été envoyée.';
  } catch (error) {
    assistantStatus.textContent = error.message;
  }
});

assistantForm.addEventListener('reset', () => {
  assistantOutput.textContent = '';
  assistantOutput.hidden = true;
  document.querySelector('#assistant-empty').hidden = false;
  assistantCopy.disabled = true;
  assistantStatus.textContent = '';
});

assistantCopy.addEventListener('click', async () => {
  try {
    if (!navigator.clipboard || !navigator.clipboard.writeText) {
      throw new Error('La copie n’est pas disponible dans ce navigateur.');
    }
    await navigator.clipboard.writeText(assistantOutput.textContent);
    assistantStatus.textContent = 'Brief copié.';
  } catch (error) {
    assistantStatus.textContent = error.message;
  }
});
