/* eslint-disable no-console */
const format = (level, message) => `[${new Date().toISOString()}] ${level} ${message}`;

module.exports = {
    info: (message) => console.log(format('INFO', message)),
    warn: (message) => console.warn(format('WARN', message)),
    error: (message, err) => console.error(format('ERROR', message), err || ''),
};
