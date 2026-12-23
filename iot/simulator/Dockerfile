FROM python:3.13-alpine
WORKDIR /app
COPY scenarios.py sender.py simulate.py ./
USER nobody
ENTRYPOINT ["python", "simulate.py"]
CMD ["run", "--loop"]
