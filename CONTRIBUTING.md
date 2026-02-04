# Contributing to AI Customer Support

Thank you for your interest in contributing! This document provides guidelines and steps for contributing.

## 🚀 Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/yourusername/ai-customer-support.git`
3. Create a branch: `git checkout -b feature/your-feature-name`
4. Make your changes
5. Test your changes
6. Commit: `git commit -m "Add: description of your changes"`
7. Push: `git push origin feature/your-feature-name`
8. Open a Pull Request

## 📋 Commit Message Convention

Use these prefixes for commit messages:

- `Add:` New feature
- `Fix:` Bug fix
- `Update:` Changes to existing functionality
- `Docs:` Documentation changes
- `Refactor:` Code refactoring
- `Test:` Adding or updating tests
- `Chore:` Maintenance tasks

## 🧪 Testing

Before submitting a PR:

```bash
# Run the application
docker-compose up -d --build

# Check health
curl http://localhost:8000/health

# Test chat endpoint
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello"}'
```

## 📝 Code Style

- Use Python 3.11+ features
- Follow PEP 8 guidelines
- Use type hints
- Write docstrings for functions and classes
- Keep functions focused and small

## 🐛 Reporting Issues

When reporting issues, please include:

1. Description of the issue
2. Steps to reproduce
3. Expected behavior
4. Actual behavior
5. Environment details (OS, Python version, etc.)

## 💡 Feature Requests

We welcome feature requests! Please:

1. Check existing issues first
2. Describe the feature clearly
3. Explain the use case
4. Consider implementation approach

## 📜 License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing! 🙏
