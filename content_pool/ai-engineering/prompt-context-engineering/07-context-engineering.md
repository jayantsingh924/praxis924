---
title: Context engineering
technology: AI Engineering
framework: Prompt & Context Engineering
level: basic
topic: ''
order: 7
summary: Deciding what to include, retrieve, and compact.
---

# Context engineering

## Main Explanation

Context engineering refers to the process of designing and optimizing the information provided to a machine learning model, particularly language models, to improve its performance and generate more accurate results. This involves deciding what data to include, retrieve, and compact to create an effective context that enables the model to understand the task, question, or prompt it is being asked to respond to.

At its core, context engineering is about providing the model with the most relevant and useful information to complete a task, while avoiding unnecessary or redundant data that can lead to confusion or decreased performance. This requires a deep understanding of the task, the model's capabilities and limitations, and the data available to inform the context.

There are several key considerations in context engineering, including:
* **Relevance**: Identifying the most relevant information to include in the context, and filtering out irrelevant data that can distract the model or decrease its performance.
* **Completeness**: Ensuring that the context provides all the necessary information for the model to complete the task, without omitting critical details or assumptions.
* **Compactness**: Presenting the context in a concise and compact format, avoiding unnecessary verbosity or repetition that can make it harder for the model to understand the task.
* **Consistency**: Maintaining consistency in the context, using standardized formats and terminology to avoid confusing the model or introducing errors.

Effective context engineering involves a combination of these considerations, as well as a deep understanding of the model's strengths and weaknesses, and the task or question being asked. By carefully designing and optimizing the context, developers can significantly improve the performance and accuracy of language models, and unlock new applications and use cases for these powerful technologies.

As context engineering continues to evolve, new techniques and strategies are being developed to improve the process, such as:
* **Active learning**: Selectively sampling the most informative data points to include in the context, and actively updating the context as new information becomes available.
* **Transfer learning**: Leveraging pre-trained models and fine-tuning them on specific tasks or datasets to create more effective contexts.
* **Meta-learning**: Training models to learn how to learn from context, and adapting to new tasks and datasets with minimal additional training.

By mastering the art of context engineering, developers can unlock the full potential of language models, and create more accurate, efficient, and effective AI systems that can tackle a wide range of complex tasks and applications.

## Practical Example

Let's consider a real-world scenario where we want to build a chatbot that provides information about movies. We'll use context engineering to decide what to include, retrieve, and compact in our conversation.

Suppose we have a user who asks: "What are the top-rated movies of 2022?" Our chatbot should respond with a list of top-rated movies. However, if the user follows up with "What about action movies?", our chatbot should filter the list to only include action movies from 2022.

Here's a Python code snippet that demonstrates this example:
```python
class MovieChatbot:
    def __init__(self):
        self.movies = [
            {"title": "Movie 1", "genre": "Action", "year": 2022, "rating": 8.5},
            {"title": "Movie 2", "genre": "Comedy", "year": 2022, "rating": 7.8},
            {"title": "Movie 3", "genre": "Action", "year": 2022, "rating": 8.8},
            # ...
        ]

    def get_top_rated_movies(self, year, genre=None):
        filtered_movies = [movie for movie in self.movies if movie["year"] == year]
        if genre:
            filtered_movies = [movie for movie in filtered_movies if movie["genre"] == genre]
        return sorted(filtered_movies, key=lambda x: x["rating"], reverse=True)

# Initialize the chatbot
chatbot = MovieChatbot()

# User asks for top-rated movies of 2022
top_rated_movies = chatbot.get_top_rated_movies(2022)
print("Top-rated movies of 2022:")
for movie in top_rated_movies:
    print(movie["title"])

# User asks for top-rated action movies of 2022
top_rated_action_movies = chatbot.get_top_rated_movies(2022, genre="Action")
print("\nTop-rated action movies of 2022:")
for movie in top_rated_action_movies:
    print(movie["title"])
```
In this example, we use context engineering to:

1. **Include** relevant information: We store the movie data in the `MovieChatbot` class, including the title, genre, year, and rating.
2. **Retrieve** relevant information: We use the `get_top_rated_movies` method to retrieve the top-rated movies for a given year and genre.
3. **Compact** the information: We filter and sort the movie data to provide a concise list of top-rated movies.

By applying context engineering principles, our chatbot can provide accurate and relevant responses to the user's queries.

## Key Principles

* Define the task and identify the relevant information to include in the context
* Determine the level of detail and specificity required for the task
* Consider the trade-off between providing too much and too little context
* Use clear and concise language to convey the context
* Prioritize the most important information and focus on the key aspects of the task
* Avoid including unnecessary or redundant information
* Use retrieval mechanisms to gather relevant data and information
* Compact the context to remove unnecessary details and improve efficiency
* Continuously evaluate and refine the context to ensure it is effective and accurate

## Summary

This lesson covers the fundamentals of context engineering, focusing on key decisions such as what information to include, how to retrieve relevant data, and techniques for compacting context to optimize performance. By the end of this lesson, learners will understand how to effectively design and manage context to improve the efficiency and accuracy of their applications.
