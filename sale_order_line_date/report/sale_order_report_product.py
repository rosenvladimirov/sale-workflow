# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, tools, fields, api, _

import logging

_logger = logging.getLogger(__name__)


class SaleReportProduct(models.AbstractModel):
    _inherit = 'sale.report.product'

    # co_name = fields.Char('Customer PO', readonly=True)
    co_id = fields.Many2one('sale.order.line.dates', 'Customer PO Request', readonly=True)
    co_date = fields.Date('Customer PO Date', readonly=True)
    # co_date_produced = fields.Date('Customer PO ready before', readonly=True)
    # , ds.date_produced as co_date_produced
    # ds.name as co_name,

    def _select(self):
        select_str = super(SaleReportProduct, self)._select()
        select_str += """,
            ds.id as co_id, ds.date_confirmed as co_date
        """
        return select_str

    def _from(self):
        form_str = super(SaleReportProduct, self)._from()
        form_str += """ LEFT JOIN sale_order_line_sale_order_line_dates_rel AS dd ON (dd.sale_order_line_id=sl.id)
                        LEFT JOIN sale_order_line_dates AS ds ON (dd.sale_order_line_dates_id=ds.id)
        """
        return form_str

    def _where_report(self):
        sql = super(SaleReportProduct, self)._where_report()
        if self._context.get('requested_sales_id', False):
            sql += "AND sale_order_id = ANY (ARRAY[%s]) " % self._context['requested_sales_id']
        return sql

    def get_cross_table(self, order_id):
        res, headers, sub_headers, footer, pages = super(SaleReportProduct, self).get_cross_table(order_id)
        if not self._context.get('requested_sales_id', False):
            # res_save = [res[0]]
            res_save = []
            # pages_save = pages
            pages_save = []
            requested_sales_ids = self.env['sale.order.line.dates']
            len_res = len(res[0][0])
            for line in order_id.order_line:
                requested_sales_ids |= line.requested_date_ids
            for line in requested_sales_ids:
                sol = order_id.order_line.filtered(lambda r: line.id in r.requested_date_ids.ids)
                if len(sol.ids) > 0:
                    date_res, date_headers, date_sub_headers, date_footer, pages = super(SaleReportProduct, self).\
                        with_context(dict(self._context, requested_sales_id=sol.ids)).get_cross_table(order_id)
                    # if len_res == 1:
                    #     date_res[0] = [{self.env['product.template']: list(date_res[0][0].values())[0]}]
                    pages_save += [line.display_name]
                    res_save.append(date_res[0])
            _logger.info("FINAL RES %s\n%s" % (res_save, pages_save))
            if res_save:
                return res_save, headers, sub_headers, footer, pages_save
        return res, headers, sub_headers, footer, pages
