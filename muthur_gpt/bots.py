"""
Bots to handle message/reponse
"""
import os
import random

import ollama

from muthur_gpt import constants


class ChatBot():
    """
    Base class to handle interaction with chat bots
    """
    def __init__(self):
        pass

    def get_reply(self, user_input):
        raise NotImplemented

    @staticmethod
    def create_bot(args, config, plugin):
        if args.debug or config.get(constants.CONFIG_KEY_DEBUG):
            return TestBot(plugin)
        else:
            return OllamaBot(plugin.build_prompt(), config, args.host, args.model)


class OllamaBot(ChatBot):
    """
    Primary bot to handle interaction with muthur via a local Ollama model
    """
    def __init__(self, prompt, config, host_arg=None, model_arg=None):
        super().__init__()
        self.prompt = prompt  # to remove
        host = host_arg or os.getenv(constants.ENVVAR_OLLAMA_HOST) or \
            config.get(constants.CONFIG_KEY_OLLAMA_HOST)
        self.host = host
        self.client = ollama.Client(host=host)
        try:
            self.client.list()
        except Exception:
            print(f"Cannot reach Ollama at {host or 'the default host'}. "
                  "Is the Ollama daemon running? Start it with `ollama serve`. "
                  "Exiting.")
            exit(1)
        system_message = {
                            "role": "system",
                            "content": prompt
                        }

        self.conversation = [system_message]
        self.model = model_arg or config.get(constants.CONFIG_KEY_OLLAMA_MODEL)

    def get_reply(self, user_input):
        user_message = {"role": "user", "content": user_input}
        self.conversation.append(user_message)
        try:
            response = self.client.chat(
                model=self.model, messages=self.conversation)
        except ollama.ResponseError as error:
            if getattr(error, "status_code", None) == 404:
                print(f"Model '{self.model}' is not available in Ollama. "
                      f"Pull it first with `ollama pull {self.model}`. Exiting.")
                exit(1)
            raise
        bot_replay = response["message"]["content"]
        # Include bot's response in the conversation for context in the next turn
        self.conversation.append(
            {"role": "assistant", "content": bot_replay})
        return bot_replay


class TestBot(ChatBot):
    """
    Bot for testing without accessing online API.
    Plugins can filter replies as necessary.
    """
    def __init__(self, plugin):
        super().__init__()
        self.plugin = plugin

    def get_reply(self, user_input):
        """
        Use test reply from plugin if implemented for this input.
        Otherwise, use placeholder.
        """
        reply = self.plugin.get_test_reply(user_input)
        if not reply:
            reply = random.choice(
                ["Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
                 "Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat.",
                 "Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur. Excepteur sint occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum."])
        return reply
