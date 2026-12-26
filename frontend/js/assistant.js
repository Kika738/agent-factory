'use strict';

const assistantDialog = document.querySelector('#assistant-dialog');
const assistantForm = document.querySelector('#assistant-form');
const assistantOutput = document.querySelector('#assistant-output');
const assistantStatus = document.querySelector('#assistant-status');
const assistantCopy = document.querySelector('#assistant-copy');

document.querySelector('#assistant-button').addEventListener('click', () => {
  assistantDialog.showModal();
  document.querySelector('#assistant-objective').focus();
});

document.querySelector('#close-assistant').addEventListener('click', () => assistantDialog.close());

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
