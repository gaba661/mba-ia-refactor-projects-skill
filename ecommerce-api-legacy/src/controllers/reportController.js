module.exports = ({ financialReportService }) => ({
    financial: async (req, res) => {
        res.json(await financialReportService.build());
    },
});
