'use strict';

const assistantDialog = document.querySelector('#assistant-dialog');
const chatInput = document.querySelector('#assistant-chat-input');
const messages = document.querySelector('#assistant-messages');

document.querySelector('#assistant-button').addEventListener('click', () => {
  assistantDialog.showModal();
  assistantDialog.scrollTop = 0;
  chatInput.focus({ preventScroll: true });
});

document.querySelector('#close-assistant').addEventListener('click', () => assistantDialog.close());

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
