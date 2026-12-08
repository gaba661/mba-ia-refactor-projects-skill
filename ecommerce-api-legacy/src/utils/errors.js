// Errors are answered as plain text, as the original API does.
class HttpError extends Error {
    constructor(status, message) {
        super(message);
        this.status = status;
    }
}

const badRequest = () => new HttpError(400, 'Bad Request');

module.exports = { HttpError, badRequest };
