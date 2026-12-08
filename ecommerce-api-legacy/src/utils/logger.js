const write = (level, stream) => (message) => stream.write(`${new Date().toISOString()} [${level}] ${message}\n`);

module.exports = {
    info: write('INFO', process.stdout),
    warn: write('WARN', process.stderr),
    error: write('ERROR', process.stderr),
};
