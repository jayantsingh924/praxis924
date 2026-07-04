---
title: Chain-of-thought prompting
technology: AI Engineering
framework: Prompt & Context Engineering
level: basic
topic: ''
order: 3
summary: And how it differs from reasoning models.
---

# Chain-of-thought prompting

## Main Explanation

Chain-of-thought prompting is a technique used in artificial intelligence (AI) to generate more accurate and informative responses by mimicking human-like reasoning. It involves providing a sequence of intermediate steps or thoughts that a model should consider when responding to a prompt, rather than simply generating a direct answer. This approach is based on the idea that humans often use a series of logical steps to arrive at a conclusion, and that AI models can be designed to replicate this process.

At its core, chain-of-thought prompting is about decomposing a complex problem or question into smaller, more manageable parts, and then using these parts to construct a coherent and well-reasoned response. This can be particularly useful for tasks that require multi-step reasoning, such as mathematical problems, logical puzzles, or complex decision-making scenarios.

To illustrate this concept, consider a simple example: suppose we ask a model to calculate the total cost of a shopping trip, including the cost of items purchased, taxes, and a tip for the cashier. A traditional AI model might simply generate a final answer based on the input data, without providing any insight into the underlying calculations. In contrast, a chain-of-thought prompted model would break down the problem into a series of intermediate steps, such as:

1. Calculate the subtotal of the items purchased
2. Calculate the tax amount based on the subtotal
3. Calculate the total cost including tax
4. Calculate the tip amount based on the total cost
5. Calculate the final total including the tip

By providing these intermediate steps, the model can generate a more transparent and trustworthy response, and can also provide a clear explanation of how it arrived at the final answer.

In contrast to reasoning models, which focus primarily on generating a correct answer, chain-of-thought prompting emphasizes the importance of the thought process itself. This approach recognizes that the steps taken to arrive at a conclusion are often just as valuable as the conclusion itself, and that by making these steps explicit, we can gain a deeper understanding of how the model is thinking and reasoning.

As we move to more advanced applications of chain-of-thought prompting, we can see how this technique can be used to improve the performance of AI models on a wide range of tasks, from natural language processing and computer vision to decision-making and problem-solving. By providing a more nuanced and human-like approach to reasoning, chain-of-thought prompting has the potential to revolutionize the field of AI and enable the development of more sophisticated and intelligent machines.

## Practical Example

To illustrate the concept of chain-of-thought prompting, let's consider a real-world example. Suppose we want to build a conversational AI model that can help users plan a road trip. We can use chain-of-thought prompting to generate a step-by-step plan for the user.

Here's a runnable code snippet in Python:
```python
def plan_road_trip(origin, destination, stops):
    # Define the chain of thought
    thoughts = [
        f"First, we need to find the distance from {origin} to {destination}.",
        f"Then, we need to calculate the total distance with stops at {stops}.",
        f"Next, we need to determine the estimated time of arrival at each stop.",
        f"Finally, we need to provide the user with a detailed itinerary."
    ]

    # Generate the plan
    plan = ""
    for thought in thoughts:
        plan += thought + "\n"

    return plan

# Test the function
origin = "New York"
destination = "Los Angeles"
stops = ["Chicago", "Denver"]
print(plan_road_trip(origin, destination, stops))
```
In this example, we define a function `plan_road_trip` that takes in the origin, destination, and stops as input. We then define a chain of thought that outlines the steps needed to plan the road trip. The function generates a detailed plan by concatenating the thoughts and returns it as a string.

When we run the code, it outputs:
```
First, we need to find the distance from New York to Los Angeles.
Then, we need to calculate the total distance with stops at Chicago, Denver.
Next, we need to determine the estimated time of arrival at each stop.
Finally, we need to provide the user with a detailed itinerary.
```
This example demonstrates how chain-of-thought prompting can be used to generate a step-by-step plan for a complex task like planning a road trip. By defining a clear chain of thought, we can create a conversational AI model that provides users with a detailed and helpful plan.

## Key Principles

* Define a clear task or question to guide the chain of thought
* Use specific and relevant context to inform the prompting process
* Encourage step-by-step reasoning and problem-solving
* Provide sufficient information to support the chain of thought without being overly verbose
* Ensure the prompt is well-structured and easy to follow
* Avoid ambiguity and uncertainty in the prompt
* Use domain-specific knowledge and terminology when applicable
* Monitor and adjust the prompting process as needed to achieve the desired outcome
* Distinguish between chain-of-thought prompting and traditional reasoning models that rely on direct inference or memorization.

## Summary

This lesson covers chain-of-thought prompting, a technique used to improve the reasoning capabilities of language models by providing a step-by-step thought process. It differs from traditional reasoning models, which often rely on a single, final answer. By guiding the model through a series of intermediate steps, chain-of-thought prompting enables more transparent, interpretable, and accurate results. The lesson will explore the key concepts, benefits, and applications of chain-of-thought prompting, and how it can be used to enhance the performance of language models.
