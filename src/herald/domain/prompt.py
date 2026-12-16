"""The instruction given to the model for one post."""

from herald.domain.shapes import PostShape


class PostPromptBuilder:
    """Builds a prompt that keeps the model inside the source passage and inside a shape."""

    def build(
        self,
        title: str,
        subtitle: str,
        passage: str,
        max_chars: int,
        channel: str,
        shape: PostShape = PostShape.HOOK_TITLE,
        kind: str = "book",
    ) -> str:
        """Return the prompt for a ``channel`` post of at most ``max_chars`` characters."""
        return (
            f"You write one social media post for the {channel} channel promoting the {kind} "
            f"'{title}: {subtitle}'.\n"
            "Use ONLY the passage below. Do not state any fact, name or claim it does not "
            "contain. You may quote at most one sentence of it exactly, inside double "
            "quotation marks, or paraphrase it. Write in the author's warm, plain voice. "
            "Do not summarize the plot, themes or characters beyond the passage. Never open "
            "with a greeting or a command such as Imagine or Discover. "
            "No hashtags, no emojis, no link (one is added for you).\n"
            f"{shape.instruction(title, kind)}\n"
            f"The post must be at most {max_chars} characters. Reply with the post text only.\n\n"
            f"PASSAGE:\n{passage}\n"
        )

    def build_community(
        self,
        name: str,
        pitch: str,
        passage: str,
        max_chars: int,
        channel: str,
        shape: PostShape = PostShape.COMMUNITY,
    ) -> str:
        """Return the prompt inviting developers to the project's Discord community."""
        return (
            f"You write one social media post for the {channel} channel inviting developers to "
            f"join the Discord community of the open-source project {name} ({pitch}).\n"
            "Use ONLY the passage below for what the project does. Do not state any fact, name "
            "or claim it does not contain, and say nothing about what is inside the Discord "
            "server beyond that people who build or use the project meet there. You may quote at "
            "most one sentence of the passage exactly, inside double quotation marks, or "
            "paraphrase it. Plain, friendly, specific; never open with a greeting. "
            "No hashtags, no emojis, no link (the invite is added for you).\n"
            f"{shape.instruction(name)}\n"
            f"The post must be at most {max_chars} characters. Reply with the post text only.\n\n"
            f"PASSAGE:\n{passage}\n"
        )

    def build_article(
        self,
        title: str,
        subtitle: str,
        material: str,
        channel: str,
        shape: PostShape,
        kind: str = "book",
    ) -> str:
        """Return the prompt for a ``channel`` article drawn from consecutive passages."""
        return (
            f"You write one article for the {channel} channel, from the {kind} '{title}: "
            f"{subtitle}'.\n"
            "Use ONLY the passages below. Do not state any fact, name or claim they do not "
            "contain; where you explain an idea, stay with what they say. You may quote at most "
            "two sentences of them exactly, inside double quotation marks. Everything else must be "
            "restated in new words: never copy more than five words in a row from the passages "
            "outside quotation marks. Write in the author's warm, plain voice, for a "
            f"reader who has not read the {kind}. Never open with a greeting or a command such as "
            "Imagine or Discover. No hashtags, no emojis, no link (one is added for you).\n"
            f"{shape.instruction(title, kind)}\n"
            "Reply with the article text only, in markdown.\n\n"
            f"PASSAGES:\n{material}\n"
        )

    def build_letter(
        self,
        title: str,
        subtitle: str,
        material: str,
        channel: str,
        shape: PostShape,
        kind: str = "book",
    ) -> str:
        """Return the prompt for a ``channel`` letter drawn from two consecutive passages."""
        return (
            f"You write one short email newsletter letter for the {channel} channel, from the "
            f"{kind} '{title}: {subtitle}'.\n"
            "Use ONLY the passages below. Do not state any fact, name or claim they do not "
            "contain; where you explain an idea, stay with what they say. You may quote at most "
            "one sentence of them exactly, inside double quotation marks. Everything else must be "
            "restated in new words: never copy more than five words in a row from the passages "
            "outside quotation marks. Write in the author's warm, plain voice, for a "
            f"reader who has not read the {kind}. Never open with a greeting or a command such as "
            "Imagine or Discover. No hashtags, no emojis, no link (one is added for you).\n"
            f"{shape.instruction(title, kind)}\n"
            "Reply with the letter text only.\n\n"
            f"PASSAGES:\n{material}\n"
        )

    def build_reword(self, draft: str, copies: list[str], kind: str = "book") -> str:
        """Return the prompt asking the model to rewrite the runs it lifted from the source."""
        listed = "\n".join(f"- {run}" for run in copies)
        return (
            f"Below is an article. These runs of words were copied from the {kind} and must be "
            "restated in completely different words, keeping the same meaning and adding no new "
            "facts:\n"
            f"{listed}\n"
            "Keep the title, every '## ' heading, the structure and the length. Reply with the "
            f"whole corrected article only, in markdown.\n\nARTICLE:\n{draft}\n"
        )
