---
title: Anatomy of a prompt
technology: AI Engineering
framework: Prompt & Context Engineering
level: basic
topic: ''
order: 1
summary: System/user/assistant roles and delimiters.
---

# Anatomy of a prompt

## Main Explanation

The concept of a prompt is fundamental to human-computer interaction, particularly in the context of artificial intelligence (AI) and natural language processing (NLP). A prompt is a cue or a message that initiates a response or an action from a system, user, or assistant. In the realm of AI engineering, understanding the anatomy of a prompt is crucial for designing effective human-computer interfaces and conversational systems.

At its core, a prompt serves as a delimiter, separating the context from the desired response. It defines the scope of the interaction, setting the stage for the user, system, or assistant to provide a relevant and accurate response. The prompt can be explicit, such as a question or a command, or implicit, such as a gesture or a tone of voice.

There are three primary roles involved in the prompt-engineering process: the system, the user, and the assistant. The system refers to the underlying technology or platform that processes and responds to the prompt. The user is the individual interacting with the system, providing input and receiving output. The assistant, often an AI-powered entity, facilitates the interaction between the user and the system, providing guidance and support.

The system, user, and assistant roles are interconnected and interdependent. The system provides the infrastructure for the interaction, while the user provides the input and context. The assistant, situated between the user and the system, interprets the prompt, clarifies ambiguities, and generates a response. Effective prompt engineering requires a deep understanding of these roles and their relationships.

Delimiters play a critical role in prompt engineering, as they separate the prompt from the response and provide context for the interaction. Common delimiters include keywords, punctuation, and special characters. For instance, in a conversational system, a question mark (?) might serve as a delimiter, indicating the end of the prompt and the beginning of the response.

As prompts become increasingly complex, the need for advanced delimiter strategies arises. This is particularly true in multimodal interactions, where users engage with systems through multiple channels, such as voice, text, and gesture. In these scenarios, delimiters must be able to accommodate multiple input modes and provide a seamless transition between them.

In conclusion, the anatomy of a prompt is a multifaceted concept that involves the interplay of system, user, and assistant roles, as well as the effective use of delimiters. By understanding the intricacies of prompts and their components, developers can design more intuitive and effective human-computer interfaces, ultimately enhancing the user experience and improving the overall performance of AI-powered systems.

## Practical Example

To illustrate the concept of system, user, and assistant roles, let's consider a simple conversational AI application. In this example, we'll design a prompt that effectively utilizes delimiters to separate the roles.

```python
# Define the system role
system_role = "You are a customer support agent."

# Define the user role
user_role = "The user is asking for help with their order."

# Define the assistant role
assistant_role = "Provide a helpful response to the user's inquiry."

# Define the user's input
user_input = "I haven't received my order yet. Can you help me?"

# Combine the roles and user input into a single prompt
prompt = f"{system_role}\n{user_role}\n{assistant_role}\n{user_input}"

# Print the generated prompt
print(prompt)
```

In this example, we use delimiters (`\n`) to separate the system, user, and assistant roles. The `system_role` variable defines the context for the conversation, the `user_role` variable provides additional information about the user's goal, and the `assistant_role` variable specifies the desired response. The `user_input` variable represents the user's question or prompt. By combining these elements, we create a clear and effective prompt that can be used to guide the conversational AI's response.

When you run this code, it will output a prompt that looks like this:
```
You are a customer support agent.
The user is asking for help with their order.
Provide a helpful response to the user's inquiry.
I haven't received my order yet. Can you help me?
```
This prompt provides a clear structure for the conversational AI to follow, ensuring that the response is relevant and helpful to the user.

## Key Principles

* Define system, user, and assistant roles to establish clear communication boundaries.
* Identify and apply delimiters to separate context, input, and output.
* Establish a shared understanding of the prompt structure and its components.
* Use explicit role specification to avoid ambiguity and confusion.
* Apply context engineering principles to optimize prompt effectiveness.
* Recognize the importance of delimiter consistency in multi-turn interactions.
* Consider the user's perspective and needs when crafting prompts and context.
* Ensure prompts are concise, clear, and well-defined to elicit desired responses.

## Summary

This lesson covers the fundamentals of prompt engineering, focusing on the roles of systems, users, and assistants, as well as the use of delimiters to define and separate these components within a prompt, providing a foundational understanding of how to effectively craft and structure prompts for optimal results.
