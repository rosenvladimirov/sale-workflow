# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, tools, fields, api, _

import logging

_logger = logging.getLogger(__name__)


class SaleReportProduct(models.AbstractModel):
    _inherit = 'sale.report.product'

    co_name = fields.Char('Customer PO', readonly=True)

    def _select(self):
        select_str = super(SaleReportProduct, self)._select()
        select_str += """,
                ds.name as co_name
        """
        return select_str

    def _from(self):
        form_str = super(SaleReportProduct, self)._from()
        form_str += """ LEFT JOIN sale_order_line_sale_order_line_dates_rel AS dd ON (dd.sale_order_line_id=sl.id)
                        LEFT JOIN sale_order_line_dates AS ds ON (dd.sale_order_line_dates_id=ds.id)
        """
        return form_str
