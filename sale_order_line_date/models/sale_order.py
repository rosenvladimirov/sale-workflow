# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, models, fields, _

import logging

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    @api.model
    def create(self, vals):
        if not vals.get("requested_date_ids") and vals.get("date_order") and vals.get("order_line"):
            for line in vals["order_line"]:
                # _logger.info("LINE %s" % line)
                if not line[2].get('requested_date_ids'):
                    line[2].update({'requested_date_ids': [(0, False, {"requested_date": vals["date_order"],
                                                                       "date_confirmed": vals["commitment_date"],
                                                                       "note": _("Automatic create date"),
                                                                       })]})
        return super(SaleOrder, self).create(vals)
